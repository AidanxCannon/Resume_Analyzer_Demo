# Resume Analyzer – Demo Version

A full-stack web application for analyzing and improving resumes using OpenAI-powered insights, designed to simulate a production-grade SaaS with authentication, payments, and AI-driven document processing. This repository represents a controlled demo snapshot intended to showcase system architecture, API design, and frontend integration.

**This is a demonstration version designed for review and evaluation. For production use, additional configuration and security hardening is required.**

---

## Features Overview

### Core Capabilities
- **Resume Analysis** – Upload a resume and job description to get AI-powered insights on relevance, clarity, and impact
- **Resume Improvement** – Get actionable suggestions for enhancing your resume content
- **Structured Resume Generation** – Generate professionally formatted resumes with structured data

### User Experience
- **Resume Builder** – Create and customize resumes with multiple templates
- **Resume Summaries** – Extract and summarize key information from resumes
- **Multi-Industry Support** – Tailored analysis for tech, finance, healthcare, marketing, sales, and general industries

### Platform Features
- **User Authentication** – JWT-based secure login and registration system
- **Stripe Payments** – Integrated payment processing for premium features
- **Dockerized Deployment** – Full-stack containerization for local and cloud environments

---

## Demo Scope & Limitations

This repository is intentionally scoped for demonstration and evaluation purposes.

**Excluded or simplified components include:**
- Proprietary prompt optimization strategies
- Advanced resume scoring heuristics
- Production-grade rate limiting and abuse prevention
- Full audit logging and analytics pipelines
- Enterprise-scale background task orchestration

The focus of this demo is system design, API structure, frontend-backend integration, and developer workflow—not proprietary AI logic. This intentional scoping protects intellectual property while demonstrating production-quality architectural patterns.

---

## Repository Structure

Below is a simplified overview of the repository layout (non-essential files omitted for clarity):

```
.
├── app.py                         # Flask application factory
├── requirements.txt               # Backend Python dependencies
├── docker-compose.yml             # Multi-service stack (frontend + backend)
├── Dockerfile                     # Backend container configuration
├── Dockerfile.frontend            # Frontend container configuration
├── Makefile                       # Convenience commands
├── init_db.py                     # Database initialization script
├── DEPLOYMENT.md                  # Deployment guide
├── .env.example                   # Environment variables template
├── models/                        # SQLAlchemy database models
│   ├── db.py
│   ├── payment.py
│   └── user_utils.py
├── routes/                        # Flask API endpoints
│   ├── analyze.py                 # Resume analysis endpoints
│   ├── auth.py                    # Authentication endpoints
│   ├── generate_resume.py         # Resume generation endpoints
│   ├── improve.py                 # Resume improvement endpoints
│   ├── payments.py                # Stripe payment endpoints
│   ├── resume_builder.py          # Resume builder endpoints
│   └── upload.py                  # File upload endpoints
├── services/                      # Business logic layer
│   ├── openai_service.py          # OpenAI API integration
│   ├── payment_service.py         # Stripe integration
│   ├── auth_service.py            # Authentication logic
│   ├── prompt_engineering.py      # AI prompt templates
│   ├── resume_generation.py       # Resume generation logic
│   ├── resume_extraction.py       # Resume parsing
│   └── resume_templates.py        # Resume formatting templates
├── utils/                         # Shared utilities
│   └── auth.py                    # JWT authentication helpers
└── resume-genius-ui/              # React + Vite frontend
    ├── src/
    │   ├── pages/                 # Application pages
    │   ├── components/            # Reusable components
    │   ├── context/               # State management
    │   ├── api.js                 # API client wrapper
    │   └── App.jsx
    ├── package.json
    └── tailwind.config.js
```

---

## Prerequisites

### For Local Development:
- **Python 3.11+**
- **Node.js 18+** (includes npm)
- **SQLite** (bundled with Python)

### For Containerized Development:
- **Docker Desktop** (or compatible container engine)
- **Make** (optional, for shortcuts)

### API Keys Required:
- **OpenAI API Key** – for resume analysis features
- **Stripe API Keys** – for payment processing (optional if payment features are disabled)

See `.env.example` for all required environment variables.

---

## Quick Start – Local Setup

### Backend Setup

```bash
# Create virtual environment
python -m venv .venv

# Activate virtual environment
.\.venv\Scripts\activate          # Windows
# source .venv/bin/activate       # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Initialize database
python init_db.py

# Configure environment
cp .env.example .env
# Edit .env with your OpenAI API key and other secrets

# Run Flask development server
python app.py
```

The backend will be available at `http://localhost:5000`.

### Frontend Setup

```bash
cd resume-genius-ui
npm install

# Run development server
npm run dev
```

The frontend will be available at `http://localhost:5173`.

---

## Environment Configuration

Copy `.env.example` to `.env` and update the following values:

```bash
cp .env.example .env
```

**Essential variables:**
- `OPENAI_API_KEY` – Required for resume analysis (get from https://platform.openai.com/api-keys)
- `STRIPE_SECRET_KEY` – For payment processing (get from https://dashboard.stripe.com/apikeys)
- `STRIPE_WEBHOOK_SECRET` – For Stripe webhook handling
- `JWT_SECRET_KEY` – Random string for JWT token signing
- `VITE_BACKEND_URL` – Backend URL (default: `http://localhost:5000`)
- `FRONTEND_URL` – Public frontend URL (Docker/production default: `http://localhost:8080`)

> ⚠️ **Important:** Never commit `.env` to version control. Use `.env.example` as a template for local setup.

---

## Running with Docker

Ensure `.env` is configured, then:

```bash
# Build container images
make build

# Start services (frontend on 8080, backend on 5000)
make up

# View logs
docker compose logs -f

# Stop services
make down
```

---

## Project Architecture

### Backend (Flask)

Key components:
- **`routes/`** – API endpoints organized by feature (analysis, auth, payments, resume generation)
- **`services/`** – Core business logic layer including OpenAI integration, Stripe payments, and resume processing
- **`models/`** – SQLAlchemy database models for users, payment sessions, and analysis history
- **`utils/`** – Shared utilities including JWT authentication decorators

### Frontend (React + Vite)

Key directories:
- **`src/pages/`** – Application pages including Home, Analyzer, Results, Login, Register, and Builder
- **`src/components/`** – Reusable UI components for forms, navigation, results display
- **`src/context/`** – React context providers for authentication and analysis state
- **`src/api.js`** – API client that automatically injects JWT tokens into requests

---

## API Endpoints Overview

Endpoint paths shown are representative; authentication and middleware may apply depending on route.

### Authentication
- `POST /register` – Create new user account
- `POST /login` – Log in and receive JWT token
- `POST /logout` – Clear session

### Resume Analysis
- `POST /analyze` – Analyze resume against job description
- `POST /improve` – Get improvement suggestions

### Resume Management
- `POST /upload` – Upload resume file (PDF/DOCX)
- `GET /history` – Retrieve analysis history
- `POST /generate` – Generate resume from structured data

### Resume Builder
- `GET /templates` – List available resume templates
- `POST /save` – Save resume version
- `GET /preview` – Preview formatted resume
- `POST /export` – Export resume as PDF/DOCX

### Payments
- `POST /create-checkout-session` – Initiate Stripe checkout
- `POST /stripe-webhook` – Handle Stripe webhook events

---

## Development Workflow

### Adding a New Feature

1. Create or update routes in `routes/` for API endpoints
2. Implement business logic in `services/`
3. Update database models in `models/` if needed
4. Create frontend components in `resume-genius-ui/src/components/`
5. Update API wrapper in `resume-genius-ui/src/api.js`
6. Test locally before committing

This structure enforces separation of concerns and keeps AI logic isolated from request handling.

### Running Tests

```bash
# Python tests
python -m compileall .
pytest tests/

# Frontend linting
cd resume-genius-ui
npm run lint
npm run lint:fix
```

---

## Troubleshooting

### Common Issues

| Issue | Solution |
|-------|----------|
| Missing OpenAI API key | Get key from https://platform.openai.com/api-keys and add to `.env` |
| Backend connection errors | Verify `VITE_BACKEND_URL` points to running backend server |
| Database errors | Run `python init_db.py` to reinitialize tables |
| Stripe webhook failures | Ensure webhook secret is correct and HTTPS endpoint is accessible |
| JWT 401 errors | Confirm `Authorization: Bearer <token>` header is included in requests |
| Port already in use | Change port in environment or kill existing process |

---

## Deployment

See **DEPLOYMENT.md** for detailed deployment instructions to:
- Render
- Railway
- DigitalOcean
- Other cloud platforms

Key deployment considerations:
- Set environment variables in production platform
- Ensure backend runs behind HTTPS before enabling Stripe
- Use platform secret managers instead of `.env` files
- Configure CORS for your domain
- Set up Stripe webhooks with production endpoint

---

## Project Technologies

**Backend:**
- Flask – Web framework
- SQLAlchemy – ORM for database
- OpenAI API – Resume analysis engine
- Stripe API – Payment processing
- PyJWT – JWT authentication

**Frontend:**
- React 18+ – UI framework
- Vite – Build tool
- Tailwind CSS – Styling
- Axios – HTTP client
- React Router – Navigation

---

## Notes for Interviewers

This repository is designed to mirror real-world SaaS development patterns while remaining safe to share publicly.

This demo showcases:
- Full-stack web application architecture with Flask and React
- Integration with third-party APIs (OpenAI, Stripe)
- User authentication and authorization using JWT
- Database design with SQLAlchemy ORM
- Responsive UI with modern CSS framework
- Docker containerization for easy deployment
- RESTful API design patterns
- Error handling and validation

The application demonstrates proficiency in:
- Backend development with Python/Flask
- Frontend development with React
- API integration and design
- Database modeling
- Payment system integration
- Authentication and security best practices
- Full-stack development workflow

---

## Getting Help

For questions or issues:
1. Check the troubleshooting section above
2. Review **DEPLOYMENT.md** for deployment-specific issues
3. Review **DESIGN_SPEC.md** for architecture details
4. Check API endpoint implementations in `routes/` files
5. Review service implementations in `services/` directory

---

## License

Please refer to the LICENSE file for licensing information.

This license applies to the demo code only and does not grant rights to proprietary systems or services not included in this repository.
