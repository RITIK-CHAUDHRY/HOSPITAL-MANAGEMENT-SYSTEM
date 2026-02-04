# Hospital Management System (HMS)

A comprehensive web-based application for managing hospital operations, including patient appointments, doctor schedules, and medical history records. Built with Python (Flask) and Bootstrap 5.

## Features

### 🏥 For Patients
*   **User-Friendly Dashboard**: View available doctors, departments, and upcoming appointments at a glance.
*   **Book Appointments**: Search for doctors by name or specialization and book appointments based on real-time availability.
*   **Doctor Profiles**: View detailed doctor profiles and their 7-day weekly schedule before booking.
*   **Medical History**: Access full appointment history, including diagnoses and prescriptions provided by doctors.
*   **Profile Management**: Update personal details and contact information securely.
*   **Appointment Management**: Reschedule or cancel upcoming appointments.

### 👨‍⚕️ For Doctors
*   **Professional Dashboard**: Manage upcoming appointments and view daily schedules.
*   **Availability Management**: Set and update weekly availability (Monday-Sunday) with specific time slots.
*   **Patient Records**: View patient medical history before or during appointments.
*   **Consultation**: Mark appointments as completed and record diagnosis, prescriptions, and treatment notes.

### 🛠 For Administrators
*   **Centralized Control**: Manage all doctors and patients from a single dashboard.
*   **User Management**: Add, edit, or remove doctor and patient accounts.
*   **System Overview**: View key statistics like total doctors, patients, and active appointments.

## Tech Stack

*   **Backend**: Python, Flask, SQLAlchemy (ORM), Flask-Login (Authentication)
*   **Frontend**: HTML5, CSS3, Bootstrap 5, FontAwesome, Google Fonts (Poppins)
*   **Database**: SQLite (default), extensible to PostgreSQL/MySQL

## Installation & Setup

1.  **Clone the Repository**
    ```bash
    git clone <https://github.com/24f1001283/Hospital-Management-System>
    ```

2.  **Create a Virtual Environment**
    ```bash
    python -m venv venv
    # Windows
    venv\Scripts\activate
    # macOS/Linux
    source venv/bin/activate
    ```

3.  **Install Dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Run the Application**
    ```bash
    python run.py
    ```
    The application will start at `http://127.0.0.1:5000`.

## Project Structure

*   `app/`: Core application package.
    *   `models.py`: Database models (User, Doctor, Patient, Appointment, etc.).
    *   `routes/`: Route handlers for different roles (auth, admin, doctor, patient).
    *   `templates/`: HTML templates organized by role.
    *   `static/`: CSS, JavaScript, and image assets.
*   `config.py`: Configuration settings.
*   `run.py`: Application entry point.

## License

This project is open-source and available for educational purposes.

