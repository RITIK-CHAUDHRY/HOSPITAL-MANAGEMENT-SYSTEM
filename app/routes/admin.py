from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from app import db
from app.models import User, Doctor, Patient, Appointment
from datetime import datetime

bp = Blueprint('admin', __name__, url_prefix='/admin')

@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    doctor_count = Doctor.query.count()
    patient_count = Patient.query.count()
    appointment_count = Appointment.query.count()
    
    return render_template('admin/dashboard.html', 
                           doctor_count=doctor_count, 
                           patient_count=patient_count, 
                           appointment_count=appointment_count,
                           now=datetime.now().strftime('%d/%m/%Y'))

@bp.route('/doctors')
@login_required
def doctors():
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    query = request.args.get('query')
    if query:
        search = f"%{query}%"
        doctors = Doctor.query.join(User).filter(
            (User.username.like(search)) | 
            (Doctor.specialization.like(search))
        ).all()
    else:
        doctors = Doctor.query.all()
        
    return render_template('admin/doctors.html', doctors=doctors)

@bp.route('/add_doctor', methods=['GET', 'POST'])
@login_required
def add_doctor():
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        specialization = request.form['specialization']
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        
        try:
            start_dt = datetime.strptime(start_time, '%H:%M')
            end_dt = datetime.strptime(end_time, '%H:%M')
            
            if end_dt <= start_dt:
                flash('End time must be after start time', 'danger')
                return redirect(url_for('admin.add_doctor'))
                
            availability = f"{start_dt.strftime('%I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
        except ValueError:
             availability = f"{start_time} - {end_time}" # Fallback
        
        if User.query.filter_by(username=username).first():
            flash('Username already exists', 'danger')
            return redirect(url_for('admin.add_doctor'))

        user = User(username=username, email=email, role='doctor')
        user.set_password(password)
        db.session.add(user)
        db.session.commit()
        
        doctor = Doctor(user_id=user.id, specialization=specialization, availability=availability)
        db.session.add(doctor)
        db.session.commit()
        
        flash('Doctor added successfully', 'success')
        return redirect(url_for('admin.doctors'))

    return render_template('admin/add_doctor.html')

@bp.route('/edit_doctor/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_doctor(id):
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    doctor = Doctor.query.get_or_404(id)
    
    if request.method == 'POST':
        new_username = request.form['username']
        
        # Check if username exists and belongs to another user
        existing_user = User.query.filter_by(username=new_username).first()
        if existing_user and existing_user.id != doctor.user.id:
            flash('Username already exists', 'danger')
            return redirect(url_for('admin.edit_doctor', id=id))
            
        start_time = request.form['start_time']
        end_time = request.form['end_time']
        
        try:
            start_dt = datetime.strptime(start_time, '%H:%M')
            end_dt = datetime.strptime(end_time, '%H:%M')
            
            if end_dt <= start_dt:
                flash('End time must be after start time', 'danger')
                return redirect(url_for('admin.edit_doctor', id=id))
                
            doctor.availability = f"{start_dt.strftime('%I:%M %p')} - {end_dt.strftime('%I:%M %p')}"
        except ValueError:
             doctor.availability = f"{start_time} - {end_time}"
            
        doctor.user.username = new_username
        doctor.user.email = request.form['email']
        doctor.specialization = request.form['specialization']
        
        db.session.commit()
        flash('Doctor details updated successfully', 'success')
        return redirect(url_for('admin.doctors'))
        
    return render_template('admin/edit_doctor.html', doctor=doctor)

@bp.route('/delete_doctor/<int:id>')
@login_required
def delete_doctor(id):
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    doctor = Doctor.query.get_or_404(id)
    user = doctor.user

    # delete the doctor profile and user. 
    # Delete associated appointments first
    
    db.session.delete(doctor)
    db.session.delete(user)
    db.session.commit()
    
    flash('Doctor deleted successfully', 'success')
    return redirect(url_for('admin.doctors'))

@bp.route('/patients')
@login_required
def patients():
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    query = request.args.get('query')
    if query:
        search = f"%{query}%"
        patients = Patient.query.join(User).filter(
            (User.username.like(search)) | 
            (User.email.like(search))
        ).all()
    else:
        patients = Patient.query.all()
        
    return render_template('admin/patients.html', patients=patients)

@bp.route('/edit_patient/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_patient(id):
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    patient = Patient.query.get_or_404(id)
    
    if request.method == 'POST':
        new_username = request.form['username']
        
        # Check if username exists and belongs to another user
        existing_user = User.query.filter_by(username=new_username).first()
        if existing_user and existing_user.id != patient.user.id:
            flash('Username already exists', 'danger')
            return redirect(url_for('admin.edit_patient', id=id))
            
        patient.user.username = new_username
        patient.user.email = request.form['email']
        patient.contact_info = request.form['contact_info']
        
        db.session.commit()
        flash('Patient details updated successfully', 'success')
        return redirect(url_for('admin.patients'))
        
    return render_template('admin/edit_patient.html', patient=patient)

@bp.route('/delete_patient/<int:id>')
@login_required
def delete_patient(id):
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    patient = Patient.query.get_or_404(id)
    user = patient.user
    
    db.session.delete(patient)
    db.session.delete(user)
    db.session.commit()
    
    flash('Patient deleted successfully', 'success')
    return redirect(url_for('admin.patients'))

@bp.route('/appointments')
@login_required
def appointments():
    if current_user.role != 'admin':
        return "Access Denied", 403
    
    appointments = Appointment.query.order_by(Appointment.date.desc(), Appointment.time.desc()).all()
    return render_template('admin/appointments.html', appointments=appointments)
