import json
import os
from typing import Dict, Any, List
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import StateGraph, END
from logging import getLogger

from app.agents.state import (
    AgentState, 
    store_impact_result, 
    store_recommendation,
    get_impact_result
)
from app.agents.prompts import REACCOMMODATION_SYSTEM_PROMPT, REACCOMMODATION_USER_PROMPT
from app.tools.impact_analyzer import FlightIropsImpactAnalysisEngineTool
from app.tools.unified_context import UnifiedReaccomContextTool
from app.utils.data_service import data_service

logger = getLogger(__name__)


class IROPSAgentWorkflow:
    """
    LangGraph workflow for IROPS reaccommodation.
    
    Flow:
    1. Impact Analysis - Analyze the delayed flight and identify affected passengers
    2. Select Next Passenger - Iterate through affected passengers
    3. Generate Recommendation - Use LLM to generate reaccommodation plan
    4. Send WhatsApp - Send recommendation to passenger
    5. Check Completion - Check if all passengers processed
    """
    
    def __init__(self, openai_api_key: str):
        self.llm = ChatOpenAI(
        model="gpt-4",
        temperature=0,
        openai_api_key=openai_api_key
        )

# Bind tools to LLM (FORCE exactly one tool call)
        self.llm_with_tools = self.llm.bind_tools(
            [UnifiedReaccomContextTool],
            tool_choice={
                    "type": "function",
                    "function": {
                                "name": "UnifiedReaccomContextTool"
                                }
                    }
        )
        
        # Bind tools to LLM
        self.llm_with_tools = self.llm.bind_tools([UnifiedReaccomContextTool])
        
        # Create the graph
        self.workflow = self._create_workflow()
    
    def _create_workflow(self) -> StateGraph:
        """Create the LangGraph workflow."""
        workflow = StateGraph(AgentState)
        
        # Add nodes
        workflow.add_node("impact_analysis", self._impact_analysis_node)
        workflow.add_node("select_passenger", self._select_passenger_node)
        workflow.add_node("generate_recommendation", self._generate_recommendation_node)
        workflow.add_node("send_whatsapp", self._send_whatsapp_node)
        
        # Set entry point
        workflow.set_entry_point("impact_analysis")
        
        # Add edges
        workflow.add_edge("impact_analysis", "select_passenger")
        workflow.add_conditional_edges(
            "select_passenger",
            self._check_passengers_remaining,
            {
                "continue": "generate_recommendation",
                "end": END
            }
        )
        workflow.add_edge("generate_recommendation", "send_whatsapp")
        workflow.add_edge("send_whatsapp", "select_passenger")
        
        return workflow.compile()
    
    def _impact_analysis_node(self, state: AgentState) -> AgentState:
        """
        Node 1: Run impact analysis to identify affected passengers.
        """
        logger.info(f"Running impact analysis for case {state['case_id']}")
        
        try:
            # Run the impact analyzer tool
            logger.info(f"Calling FlightIropsImpactAnalysisEngineTool for flight {state['flight_number']}")
            result = FlightIropsImpactAnalysisEngineTool.invoke({
                "case_id": state["case_id"],
                "flight_number": state["flight_number"],
                "delay_minutes": state["delay_minutes"]
            })
            
            logger.info(f"Impact analysis result: {result.get('impact_calculated', False)}")
            logger.info(f"Misconnected passengers: {result.get('misconnected_passenger_count', 0)}")
            
            # Store impact results for each affected passenger
            if "misconnected_passengers" in result:
                logger.info(f"Storing impact results for {len(result['misconnected_passengers'])} passengers")
                for passenger_impact in result["misconnected_passengers"]:
                    store_impact_result(
                        state["case_id"],
                        passenger_impact["pnr_number"],
                        passenger_impact["passenger_id"],
                        passenger_impact
                    )
            
            state["impact_result"] = result
            state["current_passenger_index"] = 0
            state["total_passengers"] = len(result.get("misconnected_passengers", []))
            state["completed_passengers"] = []
            
            logger.info(
                f"Impact analysis complete: {state['total_passengers']} passengers affected"
            )
            
        except Exception as e:
            logger.error(f"Error in impact analysis: {e}", exc_info=True)
            state["error"] = str(e)
            state["total_passengers"] = 0
        
        return state
    
    def _select_passenger_node(self, state: AgentState) -> AgentState:
        """
        Node 2: Select the next passenger to process.
        """
        logger.info(f"Selecting passenger: index={state['current_passenger_index']}, total={state['total_passengers']}")
        
        if state["current_passenger_index"] < state["total_passengers"]:
            misconnected = state["impact_result"]["misconnected_passengers"]
            current_passenger = misconnected[state["current_passenger_index"]]
            state["current_passenger"] = current_passenger
            logger.info(
                f"Processing passenger {state['current_passenger_index'] + 1}/"
                f"{state['total_passengers']}: {current_passenger['passenger_id']}"
            )
        else:
            state["current_passenger"] = None
            logger.info(f"All passengers processed. Ending workflow.")
        
        return state
    
    def _check_passengers_remaining(self, state: AgentState) -> str:
        """
        Conditional edge: Check if there are more passengers to process.
        """
        if state["current_passenger"] is not None:
            return "continue"
        return "end"
    
    def _generate_recommendation_node(self, state: AgentState) -> AgentState:
        """
        Node 3: Generate reaccommodation recommendation using LLM.
        """
        passenger = state["current_passenger"]
        logger.info(
            f"Generating recommendation for passenger {passenger['passenger_id']} "
            f"(PNR: {passenger['pnr_number']})"
        )
        
        try:
            # Format the prompt
            user_message = REACCOMMODATION_USER_PROMPT.format(
                case_id=state["case_id"],
                pnr_number=passenger["pnr_number"],
                passenger_id=passenger["passenger_id"]
            )
            
            messages = [
                SystemMessage(content=REACCOMMODATION_SYSTEM_PROMPT),
                HumanMessage(content=user_message)
            ]
            
            logger.info(f"Calling LLM with tools for passenger {passenger['passenger_id']}")
            
            # Call LLM with tools
            response = self.llm_with_tools.invoke(messages)
            
            # Check if tool was called
            tool_result = UnifiedReaccomContextTool.invoke({
            "case_id": state["case_id"],
            "pnr_number": passenger["pnr_number"],
            "passenger_id": passenger["passenger_id"]
            })

            # 2️⃣ Now ask LLM to make decision from context
            messages = [
            SystemMessage(content=REACCOMMODATION_SYSTEM_PROMPT),
            HumanMessage(content=json.dumps(tool_result))
            ]

            final_response = self.llm.invoke(messages)
            recommendation_text = final_response.content
            
            logger.info(f"LLM response length: {len(recommendation_text)} characters")
            
            # Parse the JSON response
            try:
                # Clean up any markdown formatting
                recommendation_text = recommendation_text.strip()
                if recommendation_text.startswith("```json"):
                    recommendation_text = recommendation_text[7:]
                if recommendation_text.startswith("```"):
                    recommendation_text = recommendation_text[3:]
                if recommendation_text.endswith("```"):
                    recommendation_text = recommendation_text[:-3]
                recommendation_text = recommendation_text.strip()
                
                logger.info(f"Parsing recommendation JSON")
                recommendation = json.loads(recommendation_text)
                
                # Store the recommendation
                store_recommendation(
                    state["case_id"],
                    passenger["pnr_number"],
                    passenger["passenger_id"],
                    recommendation
                )
                
                state["recommendation"] = recommendation
                logger.info(f"Recommendation generated and stored successfully for {passenger['passenger_id']}")
                
            except json.JSONDecodeError as e:
                logger.error(f"Failed to parse recommendation JSON: {e}")
                logger.error(f"Response text: {recommendation_text[:500]}...")
                state["recommendation"] = {
                    "case_id": state["case_id"],
                    "pnr_number": passenger["pnr_number"],
                    "passenger_id": passenger["passenger_id"],
                    "error": "JSONParseError",
                    "message": f"Failed to parse LLM response: {str(e)}"
                }
        
        except Exception as e:
            logger.error(f"Error generating recommendation: {e}", exc_info=True)
            state["recommendation"] = {
                "case_id": state["case_id"],
                "pnr_number": passenger["pnr_number"],
                "passenger_id": passenger["passenger_id"],
                "error": "GenerationError",
                "message": str(e)
            }
        
        return state
    
    def _send_whatsapp_node(self, state: AgentState) -> AgentState:
        """
        Node 4: Send WhatsApp notification to passenger (mocked).
        """
        passenger = state["current_passenger"]
        recommendation = state["recommendation"]
        
        logger.info(f"Sending WhatsApp to passenger {passenger['passenger_id']}")
        
        try:
            # Get passenger contact info
            contact = data_service.get_passenger_contact(
                passenger["pnr_number"],
                passenger["passenger_id"]
            )
            
            if contact:
                # Mock sending WhatsApp
                message = self._format_whatsapp_message(recommendation, contact)
                logger.info(f"[MOCK] WhatsApp sent to {contact.whatsAppNumber}")
                logger.info(f"[MOCK] Message: {message[:200]}...")
                state["whatsapp_sent"] = True
            else:
                logger.warning(f"No contact info found for passenger {passenger['passenger_id']}")
                state["whatsapp_sent"] = False
        
        except Exception as e:
            logger.error(f"Error sending WhatsApp: {e}")
            state["whatsapp_sent"] = False
        
        # Move to next passenger
        state["current_passenger_index"] += 1
        state["completed_passengers"].append(passenger["passenger_id"])
        
        return state
    
    def _format_whatsapp_message(self, recommendation: Dict[str, Any], contact: Any) -> str:
        """Format the WhatsApp message."""
        if "error" in recommendation:
            return f"""Dear {contact.fullName},

We're sorry, but we encountered an issue processing your reaccommodation. 
Please contact our customer service for assistance.

Case ID: {recommendation['case_id']}

Thank you for your patience."""
        
        decision = recommendation.get("decision", {})
        flight = decision.get("chosen_flight", {})
        seat = decision.get("assigned_seat", {})
        hotel = decision.get("hotel_selection", {})
        lounge = decision.get("lounge_selection", {})
        compensation = decision.get("compensation_selection", {})
        
        message = f"""Dear {contact.fullName},

Due to a flight disruption, we've rebooked you on an alternate flight:

✈️ New Flight: {flight.get('flight_number', 'N/A')}
💺 Seat: {seat.get('seat_number', 'N/A')}
⏰ Waiting Time: {recommendation.get('waiting_time_minutes', 0):.0f} minutes

"""
        
        if hotel.get("include"):
            message += f"🏨 Hotel: {hotel.get('hotel_id', 'N/A')}\n"
        
        if lounge.get("include"):
            message += f"🛋️ Lounge Access: {lounge.get('lounge_id', 'N/A')}\n"
        
        if compensation.get("compensation_level") != "NONE":
            message += f"💰 Compensation: {compensation.get('compensation_level', 'N/A')}\n"
        
        message += f"""
Case ID: {recommendation['case_id']}

We apologize for the inconvenience. Safe travels!"""
        
        return message
    
    def run(self, case_id: str, flight_number: str, delay_minutes: int) -> Dict[str, Any]:
        """
        Run the complete IROPS workflow.
        
        Args:
            case_id: Unique identifier for this disruption case
            flight_number: The delayed flight number
            delay_minutes: Number of minutes the flight is delayed
            
        Returns:
            Dictionary containing the final state and results
        """
        logger.info(f"Starting IROPS workflow for case {case_id}")
        
        initial_state: AgentState = {
            "case_id": case_id,
            "flight_number": flight_number,
            "delay_minutes": delay_minutes,
            "impact_result": None,
            "current_passenger_index": 0,
            "total_passengers": 0,
            "current_passenger": None,
            "recommendation": None,
            "whatsapp_sent": False,
            "error": None,
            "completed_passengers": []
        }
        
        logger.info(f"Initial state created for case {case_id}")
        
        # Run the workflow
        logger.info(f"Invoking LangGraph workflow for case {case_id}")
        final_state = self.workflow.invoke(
            initial_state,
            config={"recursion_limit": 50}  # Increase limit for multiple passengers
        )
        
        logger.info(f"LangGraph workflow completed for case {case_id}")
        logger.info(
            f"IROPS workflow completed for case {case_id}. "
            f"Processed {len(final_state['completed_passengers'])} passengers."
        )
        
        result = {
            "case_id": case_id,
            "status": "completed",
            "passengers_processed": len(final_state["completed_passengers"]),
            "completed_passengers": final_state["completed_passengers"],
            "error": final_state.get("error")
        }
        
        logger.info(f"Workflow result: {result}")
        
        return result


# Singleton workflow instance (will be initialized with API key from environment)
_workflow_instance = None


def get_workflow() -> IROPSAgentWorkflow:
    """Get or create the workflow instance."""
    global _workflow_instance
    if _workflow_instance is None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            raise ValueError("OPENAI_API_KEY not set in environment")
        _workflow_instance = IROPSAgentWorkflow(api_key)
    return _workflow_instance