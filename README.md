# 🎓 AI-Based Dropout Prediction and Counseling System

🔗 **Live Demo:** [https://ai-based-dropout-prediction-and.onrender.com](https://ai-based-dropout-prediction-and.onrender.com)



https://github.com/user-attachments/assets/f67bf4bc-3eb1-4969-bf08-a875ccdbf8cd



A complete, production-style academic decision-support platform that uses machine learning to identify students at risk of dropping out and generates rule-based personalized counseling recommendations.

---

## 1. 📋 Project Description
This system serves as an early-warning educational decision support tool. By analyzing multi-dimensional student data (academic records, attendance, financial factors, class and digital LMS engagement, and behavior indicators), the system calculates a student's risk of drop-out. The platform provides explainable AI indicators explaining why a student is flagged and lists actionable academic/behavioral interventions. It also features a counseling session management system for tracking student progress.

---

## 2. ✨ Features
- 🔐 **Role-Based Authentication**: Secure access portals for Administrators, Counselors, and Students.
- 📊 **Predictive Dashboard**: Visual stats of student enrollment, risk distributions, department metrics, and correlations using Chart.js.
- 🧠 **Machine Learning Pipeline**: Random Forest Classifier comparing and outperforming Logistic Regression and Decision Tree models.
- 🔍 **Explainable AI (XAI)**: Locally calculated feature impact scores that explain the specific factors contributing to a student's prediction.
- 💡 **Intervention Recommendation Engine**: Automated, rule-based academic, attendance, engagement, and financial counseling suggestions based on student risk factors.
- 🗂️ **Counseling Manager**: Log session notes, schedule follow-ups, set progress statuses, and review historic intervention sessions.
- 👤 **Detailed Profiles**: Combined page showing a student's profile, academic status, prediction history logs, and counseling activity.
- 📄 **Report Generation**: Export custom risk reports and counseling activities to downloadable CSV tables.
- 🔌 **REST API Endpoints**: Production-ready endpoints to integrate predictions and student queries.

---

## 3. 🛠️ Technology Stack
- 🐍 **Backend**: Python 3, Flask, Flask-SQLAlchemy (SQLite ORM), Flask-Login
- 🤖 **Machine Learning**: Scikit-learn, Pandas, NumPy, Joblib
- 🎨 **Frontend**: HTML5, CSS3 (Vanilla CSS Custom Layout), Bootstrap 5, FontAwesome Icons, Chart.js
- 🧪 **Testing**: Pytest

---

## 4. 🏗️ System Architecture
```text
                  +-----------------------------------+
                  |           Frontend UI             |
                  |  (Bootstrap 5, Chart.js, HTML/JS) |
                  +-----------------+-----------------+
                                    |
                                    v
                  +-----------------+-----------------+
                  |          Flask Backend            |
                  |  (Routes, Auth, Recommendation)   |
                  +--------+-----------------+--------+
                           |                 |
                           v                 v
           +---------------+---+         +---+---------------+
           |  Machine Learning |         |  SQLite Database  |
           |   (Scikit-Learn)  |         |  (SQLAlchemy ORM) |
           +-------------------+         +-------------------+
```

---

## 5. 🔄 ML Workflow
1. **Data Generation**: Creates balanced synthetic records representing historical student indicators.
2. **Preprocessing**: Missing values are imputed with median/mode. Numeric traits are standard-scaled, and categorical traits are one-hot encoded.
3. **Training & Comparison**: Fits Logistic Regression, Decision Tree, and Random Forest Classifier on 80/20 train-test splits.
4. **Selection**: Automatically selects and saves the model with the highest F1-score / Recall to maximize detection of at-risk students.
5. **Local Explainability**: Combines global Random Forest feature importances with preprocessed deviation metrics to calculate local factors (High, Medium, Low, Mitigating).

---

## 6. 🗄️ Database Design
The database structure contains the following SQLAlchemy models:
- 👤 **`User`**: Account records storing email, hashed passwords, roles (`admin`, `counselor`, `student`), and name.
- 🧑‍🎓 **`Student`**: Personal, academic, attendance, financial, behavioral, and engagement data.
- 📈 **`Prediction`**: Historic predictions storing calculated probabilities, risk level (`Low`, `Medium`, `High`), and JSON explanation arrays.
- 💬 **`CounselingSession`**: Log of discussion notes, counselor remarks, intervention plans, date, and status.
- ✅ **`Recommendation`**: Actionable counseling directives mapped to particular student risk features.

---

## 7. 🚀 Installation & Running

> 💡 **Live Version Available:** A hosted instance of this application is already deployed at **[https://ai-based-dropout-prediction-and.onrender.com](https://ai-based-dropout-prediction-and.onrender.com)** — no installation required. The steps below are only needed if you want to run the project locally for development or customization.

### Step 1: 🐍 Initialize Virtual Environment
```bash
python -m venv venv
```
Activate on Windows:
```bash
venv\Scripts\activate
```
Activate on macOS/Linux:
```bash
source venv/bin/activate
```

### Step 2: 📦 Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 3: 🗃️ Generate Dataset
```bash
python data/generate_dataset.py
```

### Step 4: 🧠 Train ML Model
```bash
python ml/train_model.py
```

### Step 5: ▶️ Run Application
```bash
python app.py
```
Open your browser and navigate to: `http://127.0.0.1:5000`

---

## 8. 🔑 Demo Credentials
The application seeds default demo credentials on database creation. These credentials work both locally and on the [live deployment](https://ai-based-dropout-prediction-and.onrender.com):

| Role | Email | Password |
|---|---|---|
| 👑 **Admin** | `admin@example.com` | `Password123` |
| 🧑‍🏫 **Counselor** | `counselor@example.com` | `Password123` |
| 🧑‍🎓 **Student** | `student@example.com` | `Password123` |

---

## 9. 📡 API Documentation

### 🔮 `POST /api/predict`
Runs a prediction for a single student dataset.
- **Payload**: JSON matching all student features.
- **Response**: Risk probability, risk level, feature explanations, and counseling recommendations.

### 📋 `GET /api/students`
Retrieves all student profiles (accessible to Admin and Counselors).
- **Response**: Array of student record dictionaries.

### 🔎 `GET /api/students/<id>`
Retrieves a specific student's details by database primary key or code.
- **Response**: Specific student record.

### ⚠️ `GET /api/high-risk-students`
Retrieves student profiles currently predicted as high risk.
- **Response**: List of student profiles with risk metrics.

### 🕒 `GET /api/predictions/<student_id>`
Retrieves the historic prediction list for a student.
- **Response**: Log of previous prediction dates, probabilities, and factors.

### 📝 `POST /api/counseling`
Logs a counseling session with discussion notes and status.
- **Payload**: JSON details of the session.
- **Response**: Created session log status.

### 📊 `GET /api/dashboard-stats`
Retrieves aggregated statistics, departmental risk, scatter plots, and trends for Chart.js.

---

## 10. 📸 Screenshots Placeholders
*Screenshots should be captured and stored in the static asset directory:*
- 🖥️ `/static/images/screenshot_dashboard.png` - Analytics dashboard with Chart.js charts.
- 🔮 `/static/images/screenshot_prediction.png` - Explainable prediction risk gauges.
- 💬 `/static/images/screenshot_counseling.png` - Counselor notes and scheduling dashboard.

---

## 11. ⚖️ Ethical Considerations & Limitations
- 🤝 **Decision-Support Only**: This system is designed to suggest supportive actions. It should not be used as a definitive or punitive measure.
- 🔒 **Data Privacy**: Student records are confidential. Ensure database files are protected and encrypted in production environments.
- 🧪 **Synthetic Data**: Default seed data is synthetically generated for academic demonstration and does not represent actual student results.
