from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import Appointment, Patient, Treatment, DoctorAvailability
from datetime import datetime, time

bp = Blueprint('doctor', __name__, url_prefix='/doctor')

@bp.route('/cancel_appointment/<int:id>')
@login_required
def cancel_appointment(id):
    if current_user.role != 'doctor':
        return "Access Denied", 403
        
    appointment = Appointment.query.get_or_404(id)
    if appointment.doctor_id != current_user.doctor_profile.id:
        return "Access Denied", 403
        
    if appointment.status == 'Completed':
        flash('Cannot cancel a completed appointment', 'warning')
        return redirect(url_for('doctor.dashboard'))
        
    appointment.status = 'Cancelled'
    db.session.commit()
    
    flash('Appointment cancelled successfully', 'success')
    return redirect(url_for('doctor.dashboard'))

@bp.route('/manage_schedule', methods=['GET', 'POST'])
@login_required
def manage_schedule():
    if current_user.role != 'doctor':
        return "Access Denied", 403
        
    doctor = current_user.doctor_profile
    
    if request.method == 'POST':
        # Clear existing schedule to replace with new one (simple approach)
        DoctorAvailability.query.filter_by(doctor_id=doctor.id).delete()
        
        days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday']
        
        for i, day in enumerate(days):
            is_available = request.form.get(f'available_{i}') == 'on'
            
            if is_available:
                start_str = request.form.get(f'start_time_{i}')
                end_str = request.form.get(f'end_time_{i}')
                
                if start_str and end_str:
                    try:
                        start_time = datetime.strptime(start_str, '%H:%M').time()
                        end_time = datetime.strptime(end_str, '%H:%M').time()
                        
                        schedule = DoctorAvailability(
                            doctor_id=doctor.id,
                            day_of_week=i,
                            start_time=start_time,
                            end_time=end_time,
                            is_available=True
                        )
                        db.session.add(schedule)
                    except ValueError:
                        pass # Ignore invalid times
        
        db.session.commit()
        flash('Schedule updated successfully', 'success')
        return redirect(url_for('doctor.dashboard'))
        
    # Get existing schedule
    schedules = {}
    existing = DoctorAvailability.query.filter_by(doctor_id=doctor.id).all()
    for s in existing:
        schedules[s.day_of_week] = s
        
    return render_template('doctor/schedule.html', schedules=schedules)


@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'doctor':
        return "Access Denied", 403
    
    # Get doctor profile
    doctor = current_user.doctor_profile
    if not doctor:
         return "Doctor profile not found", 404
         
    # Upcoming Appointments (Today onwards)
    upcoming_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor.id,
        Appointment.date >= datetime.now().date()
    ).order_by(Appointment.date.asc(), Appointment.time.asc()).all()

    # My Patients (Distinct patients who have had appointments)
    my_patients = Patient.query.join(Appointment).filter(
        Appointment.doctor_id == doctor.id
    ).distinct().all()
    
    return render_template('doctor/dashboard.html', 
                           appointments=upcoming_appointments,
                           patients=my_patients)

@bp.route('/complete_appointment/<int:id>', methods=['GET', 'POST'])
@login_required
def complete_appointment(id):
    if current_user.role != 'doctor':
        return "Access Denied", 403
    
    appointment = Appointment.query.get_or_404(id)
    if appointment.doctor_id != current_user.doctor_profile.id:
        return "Access Denied", 403
        
    if request.method == 'POST':
        diagnosis = request.form['diagnosis']
        prescription = request.form['prescription']
        notes = request.form['notes']
        
        treatment = Treatment(appointment_id=appointment.id, 
                              diagnosis=diagnosis, 
                              prescription=prescription, 
                              notes=notes)
        db.session.add(treatment)
        
        appointment.status = 'Completed'
        db.session.commit()
        
        flash('Appointment completed successfully', 'success')
        return redirect(url_for('doctor.dashboard'))
        
    return render_template('doctor/complete_appointment.html', appointment=appointment)

@bp.route('/patient_history/<int:patient_id>')
@login_required
def patient_history(patient_id):
    if current_user.role != 'doctor':
        return "Access Denied", 403
        
    patient = Patient.query.get_or_404(patient_id)
    
    # Fetch completed appointments for this patient
    history = Appointment.query.filter_by(patient_id=patient_id, status='Completed')\
                               .order_by(Appointment.date.desc()).all()
                               
    return render_template('doctor/patient_history.html', patient=patient, history=history)
