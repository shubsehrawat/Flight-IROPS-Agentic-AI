from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import List, Dict, Any
from app.models.schemas import DisruptionEvent, RecommendationRequest, RecommendationResponse
from app.agents.workflow import get_workflow
from app.agents.state import get_all_recommendations_for_case, get_recommendation
from logging import getLogger

logger = getLogger(__name__)

router = APIRouter(prefix="/api/irops", tags=["irops"])


# In-memory storage for disruption events
_disruption_events: Dict[str, Dict[str, Any]] = {}


@router.post("/disruption")
async def create_disruption_event(
    event: DisruptionEvent,
    background_tasks: BackgroundTasks
):
    """
    Create a new disruption event and trigger the IROPS workflow.
    
    This endpoint:
    1. Creates a new disruption case
    2. Triggers the impact analysis
    3. Processes all affected passengers
    4. Generates recommendations
    5. Sends WhatsApp notifications (mocked)
    
    The workflow runs in the background.
    """
    logger.info(
        f"Creating disruption event: case_id={event.case_id}, "
        f"flight={event.flight_number}, delay={event.delay_minutes}min"
    )
    
    # Store the event
    _disruption_events[event.case_id] = {
        "case_id": event.case_id,
        "flight_number": event.flight_number,
        "delay_minutes": event.delay_minutes,
        "status": "processing",
        "created_at": None  # Would be datetime in production
    }
    
    # Run the workflow in background
    background_tasks.add_task(
        run_irops_workflow,
        event.case_id,
        event.flight_number,
        event.delay_minutes
    )
    
    return {
        "case_id": event.case_id,
        "status": "processing",
        "message": "Disruption event created. Processing in background."
    }


async def run_irops_workflow(case_id: str, flight_number: str, delay_minutes: int):
    """Background task to run the IROPS workflow."""
    logger.info(f"[BACKGROUND] Starting IROPS workflow for case {case_id}")
    try:
        logger.info(f"[BACKGROUND] Getting workflow instance")
        workflow = get_workflow()
        
        logger.info(f"[BACKGROUND] Running workflow for case {case_id}, flight {flight_number}, delay {delay_minutes}min")
        result = workflow.run(case_id, flight_number, delay_minutes)
        
        logger.info(f"[BACKGROUND] Workflow completed for case {case_id}")
        logger.info(f"[BACKGROUND] Result: {result}")
        
        # Update event status
        if case_id in _disruption_events:
            _disruption_events[case_id]["status"] = "completed"
            _disruption_events[case_id]["result"] = result
            logger.info(f"[BACKGROUND] Updated disruption event status to completed")
        
        logger.info(f"IROPS workflow completed for case {case_id}")
    except Exception as e:
        logger.error(f"[BACKGROUND] Error in IROPS workflow for case {case_id}: {e}", exc_info=True)
        if case_id in _disruption_events:
            _disruption_events[case_id]["status"] = "failed"
            _disruption_events[case_id]["error"] = str(e)


@router.get("/disruption/{case_id}")
async def get_disruption_event(case_id: str):
    """Get the status of a disruption event."""
    if case_id not in _disruption_events:
        raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
    
    return _disruption_events[case_id]


@router.get("/disruption")
async def get_all_disruption_events():
    """Get all disruption events."""
    return list(_disruption_events.values())


@router.get("/recommendations/{case_id}")
async def get_case_recommendations(case_id: str):
    """Get all recommendations for a case."""
    recommendations = get_all_recommendations_for_case(case_id)
    
    if not recommendations:
        # Check if case exists
        if case_id not in _disruption_events:
            raise HTTPException(status_code=404, detail=f"Case {case_id} not found")
        
        # Case exists but no recommendations yet
        event = _disruption_events[case_id]
        if event["status"] == "processing":
            return {
                "case_id": case_id,
                "status": "processing",
                "recommendations": []
            }
        elif event["status"] == "failed":
            return {
                "case_id": case_id,
                "status": "failed",
                "error": event.get("error"),
                "recommendations": []
            }
    
    return {
        "case_id": case_id,
        "status": "completed",
        "recommendations": recommendations
    }


@router.get("/recommendations/{case_id}/{pnr_number}/{passenger_id}")
async def get_passenger_recommendation(
    case_id: str,
    pnr_number: str,
    passenger_id: str
):
    """Get recommendation for a specific passenger."""
    recommendation = get_recommendation(case_id, pnr_number, passenger_id)
    
    if not recommendation:
        raise HTTPException(
            status_code=404,
            detail=f"No recommendation found for passenger {passenger_id} in case {case_id}"
        )
    
    return recommendation


@router.post("/recommendations/generate")
async def generate_single_recommendation(request: RecommendationRequest):
    """
    Generate a recommendation for a single passenger.
    
    This is useful for manual processing or testing.
    """
    try:
        workflow = get_workflow()
        
        # Import the tools directly
        from app.tools.unified_context import UnifiedReaccomContextTool
        
        # Get context
        context = UnifiedReaccomContextTool.invoke({
            "case_id": request.case_id,
            "pnr_number": request.pnr_number,
            "passenger_id": request.passenger_id
        })
        
        if "errors" in context and context["errors"]:
            raise HTTPException(
                status_code=400,
                detail=f"Error getting context: {context['errors']}"
            )
        
        # Generate recommendation using the workflow's LLM
        from app.agents.prompts import REACCOMMODATION_SYSTEM_PROMPT, REACCOMMODATION_USER_PROMPT
        from langchain_core.messages import HumanMessage, SystemMessage
        import json
        
        user_message = REACCOMMODATION_USER_PROMPT.format(
            case_id=request.case_id,
            pnr_number=request.pnr_number,
            passenger_id=request.passenger_id
        )
        
        messages = [
            SystemMessage(content=REACCOMMODATION_SYSTEM_PROMPT),
            HumanMessage(content=user_message),
            HumanMessage(content=json.dumps(context))
        ]
        
        response = workflow.llm.invoke(messages)
        
        # Parse response
        recommendation_text = response.content.strip()
        if recommendation_text.startswith("```json"):
            recommendation_text = recommendation_text[7:]
        if recommendation_text.startswith("```"):
            recommendation_text = recommendation_text[3:]
        if recommendation_text.endswith("```"):
            recommendation_text = recommendation_text[:-3]
        recommendation_text = recommendation_text.strip()
        
        recommendation = json.loads(recommendation_text)
        
        return recommendation
    
    except json.JSONDecodeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to parse LLM response: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Error generating recommendation: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Error generating recommendation: {str(e)}"
        )