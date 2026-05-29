# QR-Based Pharmacy System

A QR-based Pharmacy Management System developed using Flask, Python, SQLite, HTML, CSS, and JavaScript. The system enables pharmacists and healthcare professionals to create digital prescriptions, generate QR codes, and provide patients with easy access to medication schedules and reminders.

---

## Project Overview

The QR-Based Pharmacy System is designed to simplify prescription management by replacing paper-based prescriptions with digital records. Each prescription is associated with a unique QR code that patients can scan to access their medication schedule, dosage instructions, and reminder options.

The system improves accessibility, reduces paperwork, and helps patients follow their medication schedules more effectively.

---

## Key Features

### Prescription Management
- Create digital prescriptions
- Store patient information securely
- Add multiple medicines to a prescription
- Manage dosage instructions and timings

### QR Code Generation
- Generate a unique QR code for every prescription
- Provide instant access to medication schedules
- Download QR codes as PNG images
- Print QR codes for patients

### Patient Access
- Scan QR code using any smartphone
- View medicine schedules online
- Access dosage instructions
- Set daily medication reminders

### Data Storage
- Store patient records
- Store prescription details
- Maintain medicine schedules
- SQLite database integration

---

## Technology Stack

### Frontend
- HTML5
- CSS3
- JavaScript

### Backend
- Python
- Flask

### Database
- SQLite

### Libraries
- qrcode
- Pillow

---

## Project Structure

```text
QR-Based-Pharmacy-System/
│
├── app.py
├── index.html
├── schedule.html
├── qrGenerator.html
├── qr.js
├── qrGenerator.css
├── pharmacyqr.db
│
├── screenshots/
│   ├── home.png
│   ├── qr-code.png
│   └── schedule.png
│
└── README.md
```

---

## Installation

### Clone the Repository

```bash
git clone https://github.com/piyushtyagi9826-pixel/QR-Based-pharmacy-System.git
```

```bash
cd QR-Based-pharmacy-System
```

### Create a Virtual Environment

```bash
python -m venv venv
```

### Activate the Virtual Environment

#### Windows

```bash
venv\Scripts\activate
```

#### Linux/macOS

```bash
source venv/bin/activate
```

### Install Required Dependencies

```bash
pip install flask qrcode pillow
```

---

## Running the Application

Start the Flask server using:

```bash
python app.py
```

The application will be available at:

```text
http://localhost:5000
```

---

## System Workflow

```text
Healthcare Professional
          │
          ▼
Enter Patient Information
          │
          ▼
Add Medicines and Dosage Schedule
          │
          ▼
Create Prescription
          │
          ▼
Store Data in Database
          │
          ▼
Generate Unique QR Code
          │
          ▼
Patient Scans QR Code
          │
          ▼
View Medication Schedule
          │
          ▼
Set Daily Medication Reminders
```

---

## Database Design

### Patients Table

| Field | Type |
|---------|---------|
| id | INTEGER |
| name | TEXT |
| phone | TEXT |
| age | INTEGER |

### Prescriptions Table

| Field | Type |
|---------|---------|
| id | INTEGER |
| rx_code | TEXT |
| patient_id | INTEGER |
| created_at | TEXT |

### Medicines Table

| Field | Type |
|---------|---------|
| id | INTEGER |
| prescription_id | INTEGER |
| name | TEXT |
| instruction | TEXT |
| frequency | INTEGER |
| time_morning | TEXT |
| time_afternoon | TEXT |
| time_night | TEXT |

---

## API Endpoints

### Create Prescription

```http
POST /api/prescription
```

### Retrieve Prescription

```http
GET /api/prescription/<rx_code>
```

### Retrieve All Prescriptions

```http
GET /api/prescriptions
```

### Download QR Code

```http
GET /api/qr-image/<rx_code>
```

### Generate Reminder File

```http
GET /api/alarm.ics
```

---

## Future Scope

- SMS reminder integration
- Email notification support
- Administrative dashboard
- Doctor authentication system
- Patient authentication system
- Cloud database integration
- Multi-pharmacy support
- Prescription analytics
- Medication compliance tracking

---

## Author

**Piyush Tyagi**  
B.Tech in Computer Science Engineering  
Medi-Caps University

GitHub: https://github.com/piyushtyagi9826-pixel

---

## License

This project is licensed under the MIT License.
