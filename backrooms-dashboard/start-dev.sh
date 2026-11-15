#!/bin/bash
# Development start script for Backrooms Dashboard

set -e

echo "🚀 Starting Backrooms Dashboard..."

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
cd "$SCRIPT_DIR"

# Check for required tools
check_requirements() {
    echo -e "${CYAN}Checking requirements...${NC}"
    
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Error: Python 3 is required${NC}"
        exit 1
    fi
    
    if ! command -v node &> /dev/null; then
        echo -e "${RED}Error: Node.js is required${NC}"
        exit 1
    fi
    
    echo -e "${GREEN}✓ Requirements satisfied${NC}"
}

# Install backend dependencies
setup_backend() {
    echo -e "${CYAN}Setting up backend...${NC}"
    cd "$SCRIPT_DIR/.."
    
    if [ ! -d "venv" ]; then
        echo "Creating virtual environment..."
        python3 -m venv venv
    fi
    
    source venv/bin/activate 2>/dev/null || . venv/bin/activate
    pip install -q -r backrooms-dashboard/backend/requirements.txt
    
    echo -e "${GREEN}✓ Backend ready${NC}"
}

# Install frontend dependencies
setup_frontend() {
    echo -e "${CYAN}Setting up frontend...${NC}"
    cd "$SCRIPT_DIR/frontend"
    
    if [ ! -d "node_modules" ]; then
        npm install
    fi
    
    echo -e "${GREEN}✓ Frontend ready${NC}"
}

# Start services
start_services() {
    echo ""
    echo -e "${YELLOW}Starting services...${NC}"
    echo ""
    
    # Start backend
    cd "$SCRIPT_DIR/.."
    source venv/bin/activate 2>/dev/null || . venv/bin/activate
    cd backrooms-dashboard/backend
    python main.py &
    BACKEND_PID=$!
    
    # Wait for backend to start
    sleep 2
    
    # Start frontend
    cd "$SCRIPT_DIR/frontend"
    npm run dev &
    FRONTEND_PID=$!
    
    echo ""
    echo -e "${GREEN}╔════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${GREEN}║                                                            ║${NC}"
    echo -e "${GREEN}║  🎛️  Backrooms Dashboard                                   ║${NC}"
    echo -e "${GREEN}║                                                            ║${NC}"
    echo -e "${GREEN}║  Frontend:  http://localhost:5173                          ║${NC}"
    echo -e "${GREEN}║  Backend:   http://localhost:8000                          ║${NC}"
    echo -e "${GREEN}║  API Docs:  http://localhost:8000/docs                     ║${NC}"
    echo -e "${GREEN}║                                                            ║${NC}"
    echo -e "${GREEN}║  Press Ctrl+C to stop                                      ║${NC}"
    echo -e "${GREEN}║                                                            ║${NC}"
    echo -e "${GREEN}╚════════════════════════════════════════════════════════════╝${NC}"
    echo ""
    
    # Handle Ctrl+C
    trap "echo ''; echo 'Stopping services...'; kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit 0" SIGINT SIGTERM
    
    # Wait for both processes
    wait
}

# Main
check_requirements
setup_backend
setup_frontend
start_services
