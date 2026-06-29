# Flight IROPS Agent - Complete System

Imagine you're traveling from **Delhi to New York** with a connecting flight through **Dubai**. Due to an unexpected delay of your first flight, you are at risk of missing your connecting flight from Dubai to New York.

This is where our **Flight IROPS (Irregular Operations) Agent** comes in. The system automatically detects disruptions and proactively assists affected passengers by performing the following tasks:

## 1. Identify Impacted Passengers

Analyze the flight delay and identify all passengers who are likely to miss their connecting flights based on their itinerary and the available minimum connection time (MCT).

## 2. Generate Personalized Recovery Recommendations

For each impacted passenger, the agent automatically generates the most appropriate recovery plan, which may include:

- ✈️ Rebooking on the next available flight
- 💺 Assigning a new seat
- 🍽️ Providing meal or food vouchers
- 🛋️ Granting lounge access for extended layovers
- 🏨 Arranging hotel accommodation for overnight delays

The recommendations are personalized based on airline policies, passenger profile, flight availability, and the duration of the disruption.

## 3. Notify Passengers via WhatsApp

Once the recovery plan is finalized, the system automatically sends a personalized WhatsApp message to each affected passenger containing:

- Updated flight itinerary
- New boarding details
- Seat assignment
- Meal voucher information
- Lounge access details
- Hotel booking information (if applicable)

This ensures passengers receive timely assistance without having to wait in long customer service queues.

## Benefits

- ✅ Automatically identifies impacted passengers
- ✅ Generates personalized recovery plans in seconds
- ✅ Reduces manual effort for airline operations teams
- ✅ Improves passenger satisfaction through proactive communication
- ✅ Minimizes operational disruption during flight delays

---

**Result:** Instead of manually handling hundreds of disrupted passengers, the Flight IROPS Agent automates the entire disruption management process, enabling airlines to respond faster while delivering a seamless and stress-free experience for passengers.

## 🎯 Overview

This system automatically handles flight disruptions by:
1. **Analyzing Impact** - Identifies passengers at risk of missing connections
2. **Generating Recommendations** - AI-powered reaccommodation using GPT-4
3. **Managing Services** - Books alternate flights, hotels, lounges, and compensation
4. **Notifying Passengers** - Sends personalized WhatsApp messages

## 🏗️ Architecture

```
┌─────────────────┐
│   Next.js UI    │  ← User triggers disruption event
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   FastAPI       │  ← REST API serving data & managing workflow
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────────┐
│         LangGraph Workflow              │
│  ┌───────────────────────────────────┐  │
│  │  1. Impact Analysis Agent         │  │
│  │     ├─ Calculate MCT              │  │
│  │     ├─ Identify misconnections    │  │
│  │     └─ Prioritize passengers      │  │
│  └───────────────┬───────────────────┘  │
│                  │                       │
│  ┌───────────────▼───────────────────┐  │
│  │  2. Recommendation Agent (GPT-4)  │  │
│  │     ├─ Unified Context Tool       │  │
│  │     ├─ Choose alternate flight    │  │
│  │     ├─ Assign seat                │  │
│  │     ├─ Select hotel/lounge        │  │
│  │     └─ Determine compensation     │  │
│  └───────────────┬───────────────────┘  │
│                  │                       │
│  ┌───────────────▼───────────────────┐  │
│  │  3. WhatsApp Agent (Mocked)       │  │
│  │     └─ Send notification          │  │
│  └───────────────────────────────────┘  │
└─────────────────────────────────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.10+
- Node.js 18+
- OpenAI API key

### 1. Setup Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY

# Run server
python -m app.main
```

Backend will run on http://localhost:8000

### 2. Setup Frontend

```bash
cd frontend

# Install dependencies
npm install

# Configure environment
cp .env.example .env.local
# Edit if backend is on different URL

# Run development server
npm run dev
```

Frontend will run on http://localhost:3000

### 3. Test the System

1. Open http://localhost:3000
2. Select flight "DL8471" (Bangalore → Paris)
3. Set delay to 90 minutes
4. Click "Trigger Disruption"
5. Watch the AI agents work!

## 📁 Project Structure

```
flight-irops-agent/
├── backend/
│   ├── app/
│   │   ├── agents/          # LangGraph workflow & agents
│   │   │   ├── workflow.py  # Main LangGraph workflow
│   │   │   ├── prompts.py   # GPT-4 prompt templates
│   │   │   └── state.py     # State management
│   │   ├── api/             # FastAPI routes
│   │   │   ├── data_routes.py    # Data endpoints
│   │   │   └── irops_routes.py   # IROPS endpoints
│   │   ├── tools/           # LangChain tools
│   │   │   ├── impact_analyzer.py      # Impact analysis
│   │   │   └── unified_context.py      # Context gathering
│   │   ├── utils/           # Utilities
│   │   │   ├── data_service.py   # Data loader
│   │   │   └── meal_voucher.py   # Voucher generator
│   │   ├── models/          # Pydantic schemas
|   |   ├── backup/            # JSON files for the backup data
│   │   ├── data/            # JSON data files
│   │   └── main.py          # FastAPI app
│   └──requirements.txt
│   
│
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── page.tsx     # Main dashboard
│   │   │   └── layout.tsx   # Root layout
│   │   ├── components/      # React components
│   │   ├── lib/
│   │   │   └── api.ts       # API client
│   │   └── types/
│   │       └── index.ts     # TypeScript types
│   └── package.json
│   
│
└── README.md (this file)
```

## 🔧 Key Features

### 1. Impact Analysis

Automatically identifies affected passengers based on:
- Minimum Connection Time (MCT)
- New arrival time vs connection departure
- Priority scoring (loyalty tier, SSRs, fare class)

### 2. Intelligent Recommendations

GPT-4 powered decisions considering:
- **Flight Selection**: MCT compliance, same-day preference, loyalty tier
- **Seat Assignment**: SSR requirements, loyalty priority, seat type preferences
- **Hotel/Lounge**: Waiting time, passenger tier, special needs (MEDA, WCHR)
- **Compensation**: Wait time and passenger priority

### 3. Priority Scoring

Passengers ranked by:
- Minutes short of MCT (up to 40 points)
- Loyalty tier (Diamond=30, Platinum=25, Gold=20, Silver=10)
- Special Service Requests (MEDA, WCHR, BLND, DEAF = +30 points)
- Fare class (J=20, D=15, Y=10, M=5, B=2)

Priority Tiers: CRITICAL (80+), HIGH (60-79), MEDIUM (40-59), LOW (<40)

### 4. Compensation Logic

- **NONE**: Waiting < 4 hours AND Low priority
- **STANDARD**: 4-8 hours wait OR misconnection
- **ENHANCED**: Waiting ≥ 8 hours OR High/Critical priority

### 5. Hotel vs Lounge Logic

**Hotel provided if:**
- Waiting ≥ 8 hours, OR
- Overnight wait (different calendar day), OR
- Passenger has MEDA/WCHR and priority ≥ MEDIUM

**Lounge provided if (no hotel):**
- Waiting ≥ 4 hours, OR
- Loyalty tier is Silver/Gold/Platinum, OR
- Traveling in Business/Premium cabin

## 🎮 Usage Examples

### Scenario 1: Simple Delay

```bash
# API Call
curl -X POST http://localhost:8000/api/irops/disruption \
  -H "Content-Type: application/json" \
  -d '{
    "case_id": "CASE001",
    "flight_number": "DL8471",
    "delay_minutes": 90
  }'

# Result: 
# - Passengers identified
# - Recommendations generated
# - WhatsApp messages sent
```

### Scenario 2: Check Results

```bash
# Get all recommendations for a case
curl http://localhost:8000/api/irops/recommendations/CASE001

# Get specific passenger recommendation
curl http://localhost:8000/api/irops/recommendations/CASE001/PNR005/PAX005
```

## 📊 Data Model

### Flight Data
- `flights.json`: Flight schedules
- `flightstatus.json`: Current statuses and delays
- `availability.json`: Alternate flight options
- `seat-maps.json`: Seat availability and configurations

### Passenger Data
- `pnr-service-passengers.json`: Bookings and itineraries
- `passenger-contacts.json`: Contact information

### Airport Services
- `hotels.json`: Airport hotels with rates and amenities
- `lounges.json`: Lounge access rules and facilities
- `mct.json`: Minimum connection times by airport

## 🔌 API Documentation

### Data Endpoints

- `GET /api/flights` - All flights
- `GET /api/flights/{flight_number}` - Specific flight
- `GET /api/flightstatus` - All statuses
- `GET /api/availability?origin=X&destination=Y` - Alternate flights
- `GET /api/seatmap?flightNumber=X` - Seat availability
- `GET /api/lounges?airportCode=X` - Airport lounges
- `GET /api/hotels?airportCode=X` - Airport hotels
- `GET /api/routing/mct?airportCode=X` - Connection time

### IROPS Endpoints

- `POST /api/irops/disruption` - Create disruption (triggers workflow)
- `GET /api/irops/disruption/{case_id}` - Get status
- `GET /api/irops/recommendations/{case_id}` - Get all recommendations
- `POST /api/irops/recommendations/generate` - Generate single recommendation

Full API docs: http://localhost:8000/docs

## 🧪 Testing

### Test Impact Analysis

```python
# Test with flight DL8471, 90 minute delay
# Expected: 7 passengers affected
# - 5 misconnecting to JFK flights
# - Priority scores calculated
# - Sorted by priority
```

### Test Recommendation Agent

```python
# Test passenger PAX005 (Gold tier, MEDA SSR)
# Expected recommendation:
# - Flight: DL263 (earliest suitable)
# - Seat: Forward aisle in Business
# - Hotel: Yes (MEDA + priority)
# - Compensation: ENHANCED (High priority)
```

### Test Frontend

1. Create disruption: CASE001, DL8471, 90 min delay
2. Verify impact analysis completes
3. Check recommendations appear
4. Confirm auto-refresh works
5. Validate recommendation details

## 🛠️ Development

### Adding New Features

1. **New Tool**: Add to `backend/app/tools/`
2. **New Agent**: Modify `backend/app/agents/workflow.py`
3. **New Prompt**: Edit `backend/app/agents/prompts.py`
4. **New UI**: Add component to `frontend/src/components/`

### Customizing Prompts

Edit `backend/app/agents/prompts.py`:
- Modify decision logic
- Adjust priority calculations
- Change output format

### Extending Data Model

1. Add fields to `backend/app/models/schemas.py`
2. Update JSON files in `backend/app/data/`
3. Modify `backend/app/utils/data_service.py` to load new data

## 🚀 Deployment

### Backend (FastAPI)

```bash
# Using Uvicorn
uvicorn app.main:app --host 0.0.0.0 --port 8000

# Using Docker
docker build -t irops-backend ./backend
docker run -p 8000:8000 -e OPENAI_API_KEY=xxx irops-backend
```

### Frontend (Next.js)

```bash
# Build for production
npm run build
npm start

# Using Docker
docker build -t irops-frontend ./frontend
docker run -p 3000:3000 irops-frontend
```

### Environment Variables

**Backend (.env):**
```
OPENAI_API_KEY=your_key
API_HOST=0.0.0.0
API_PORT=8000
FRONTEND_URL=http://localhost:3000
```

**Frontend (.env.local):**
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

## 📝 Notes

- WhatsApp integration is currently mocked (logs messages)
- Data stored in-memory; use database for production
- LangGraph workflows are synchronous
- GPT-4 API calls have rate limits

## 🔮 Future Enhancements

- [ ] Real Twilio WhatsApp integration
- [ ] PostgreSQL database
- [ ] Real-time WebSocket updates
- [ ] Multi-language support
- [ ] Mobile app
- [ ] Advanced analytics dashboard
- [ ] ML-based delay prediction
- [ ] Automated testing suite

## 📄 License

MIT

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📞 Support

For issues or questions:
- Check documentation in backend/README.md and frontend/README.md
- Review API docs at http://localhost:8000/docs
- Open an issue on GitHub

---

Built with ❤️ using LangChain, LangGraph, GPT-4, FastAPI, and Next.js
