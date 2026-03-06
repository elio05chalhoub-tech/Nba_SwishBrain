# NBA AI Predictor

NBA AI Predictor is a full-stack application that provides real-time predictions for NBA games using Machine Learning.

## Architecture
The project consists of two main parts:
- **Backend:** A Python Flask API that scrapes data (ESPN, Rotowire), cleans it, and uses trained XGBoost models to predict game outcomes and scores.
- **Frontend:** A React/Vite application that displays today's games, allows selection of custom matchups, and presents the prediction results along with team stats and injury reports.

## Features
- **Real-time Predictions:** Predicts the winner and the final score of NBA matchups.
- **Data Scraping:** Automatically fetches the latest schedule, lineups, and injury reports from ESPN and Rotowire.
- **Machine Learning Models:** Utilizes XGBoost Classifier (for winner prediction) and XGBoost Regressor (for score prediction).
- **Interactive UI:** A modern web interface to view upcoming games, select custom matchups, and analyze the prediction confidence, betting analysis, and head-to-head stats.
- **News & Scores:** Displays latest NBA news and recent game scores.

## Installation & Setup

### 1. Backend (Python/Flask)
Navigate to the root directory and install the required Python packages:

```bash
pip install -r requirements.txt
```

Start the Flask server:
```bash
python api.py
```
*The server will run on `http://localhost:5000`*

### 2. Frontend (React/Vite)
Navigate to the frontend directory (`nba-ai-predictor`):

```bash
cd nba-ai-predictor
npm install
```

Start the development server:
```bash
npm run dev
```
*The frontend will be accessible on `http://localhost:5173`*

## Project Structure
- `api.py`: Main Flask API entry point.
- `models/`: Contains the trained machine learning models (`.pkl` files).
- `data/`: Contains raw and cleaned CSV data files used for training and prediction.
- `nba-ai-predictor/`: The React frontend codebase.
- See `PROJECT_STRUCTURE.md` for a complete breakdown of the files.
- See `README_API.md` for detailed information on the API endpoints.

## Tech Stack
- **Backend:** Python, Flask, Pandas, Scikit-learn, XGBoost, BeautifulSoup
- **Frontend:** React, TypeScript, Vite, TailwindCSS (assumed)
