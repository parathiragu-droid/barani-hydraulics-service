# Barani Hydraulics Customer Complaint & Service Management System

A complete working full-stack college project for managing customer service complaints for hydraulic machines.

## Features

*   **Customer Chatbot (Web)**: Interactive UI to register complaints, track status, and submit feedback without needing to login.
*   **Engineer Portal**: Dedicated dashboard for assigned engineers to accept tickets, schedule visit dates/times, mark jobs as in-progress, and complete them with work-done details.
*   **Admin Dashboard**: Centralized management panel with statistical charts, monitoring tools, and overview of all complaints.
*   **Smart Routing**: Automatic complaint classification and assignment to the correct department/engineer based on issue keywords.
*   **Status Tracking**: Real-time ticket timeline (New -> Accepted -> Visit Scheduled -> In Progress -> Completed -> Closed).

## Technology Stack

*   **Frontend**: React, Vite, Bootstrap, Chart.js, Lucide Icons
*   **Backend**: Python, FastAPI, SQLAlchemy
*   **Database**: SQLite (Default for easy running) / MS SQL Server Express
*   **Authentication**: JWT (JSON Web Tokens)

## Setup Instructions (Windows)

### Prerequisites
*   Python 3.10+
*   Node.js 18+

### 1. Database Configuration
By default, the project uses **SQLite** for zero-configuration setup, which is ideal for a demo. 
If you want to use **Microsoft SQL Server Express**:
1. Open `backend/app/database.py`.
2. Uncomment the MS SQL Server connection string and update the credentials.
3. Ensure the ODBC Driver 17 for SQL Server is installed on your Windows machine.

### 2. Backend Setup
1. Open a terminal and navigate to the backend folder:
   ```cmd
   cd backend
   ```
2. Create and activate a virtual environment:
   ```cmd
   python -m venv venv
   .\venv\Scripts\activate
   ```
3. Install dependencies:
   ```cmd
   pip install -r requirements.txt
   ```
   *(Note: Ensure bcrypt is installed successfully. If you get passlib compatibility issues, run `pip install bcrypt==4.0.1`)*
4. Seed the database with demo data:
   ```cmd
   python seed.py
   ```
5. Start the backend server:
   ```cmd
   run_backend.bat
   ```
   *The API will run at http://localhost:8000*
   *Swagger Docs: http://localhost:8000/docs*

### 3. Frontend Setup
1. Open a new terminal and navigate to the frontend folder:
   ```cmd
   cd frontend
   ```
2. Install dependencies:
   ```cmd
   npm install
   ```
3. Start the React development server:
   ```cmd
   run_frontend.bat
   ```
   *The Web App will open at http://localhost:5173*

## Demo Credentials

**Admin Login**
*   Username: `admin`
*   Password: `admin123`

**Engineer Login**
*   Username: `arun`
*   Password: `eng123`

## Testing the Flow
1. Open the Customer Support chatbot.
2. Enter Machine Serial: `BH2026001`
3. Enter complaint: "Oil is leaking"
4. Note the Complaint ID (e.g. `CMP001`).
5. Login as Engineer (`arun`) and Accept -> Schedule -> Start -> Complete the task.
6. Check Admin Dashboard to see the statistics update.
