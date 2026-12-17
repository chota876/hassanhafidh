import os, io, csv, secrets
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, flash, session, send_file, abort
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from sqlalchemy import func
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'change-this-secret-before-production-' + secrets.token_hex(8))
uri = os.environ.get('DATABASE_URL', 'sqlite:///school_results.db')
if uri.startswith('postgres://'): uri = uri.replace('postgres://', 'postgresql://', 1)
if uri.startswith('postgresql://') and 'sslmode' not in uri: uri += ('&' if '?' in uri else '?') + 'sslmode=require'
app.config['SQLALCHEMY_DATABASE_URI'] = uri
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024
db = SQLAlchemy(app)

class User(db.Model):
    id=db.Column(db.Integer, primary_key=True); username=db.Column(db.String(80), unique=True, nullable=False)
    password_hash=db.Column(db.String(255), nullable=False); role=db.Column(db.String(20), nullable=False, default='student')
    student_id=db.Column(db.Integer, db.ForeignKey('student.id'), nullable=True)
class Student(db.Model):
    id=db.Column(db.Integer, primary_key=True); exam_no=db.Column(db.String(40), unique=True, nullable=False)
    full_name=db.Column(db.String(160), nullable=False); form=db.Column(db.Integer, nullable=False)
    stream=db.Column(db.String(40)); active=db.Column(db.Boolean, default=True)
class Exam(db.Model):
    id=db.Column(db.Integer, primary_key=True); title=db.Column(db.String(100), nullable=False)
    year=db.Column(db.Integer, nullable=False); form=db.Column(db.Integer, nullable=False)
    exam_type=db.Column(db.String(40), nullable=False, default='Terminal'); published=db.Column(db.Boolean, default=False)
    created_at=db.Column(db.DateTime, default=datetime.utcnow)
class Result(db.Model):
    id=db.Column(db.Integer, primary_key=True); exam_id=db.Column(db.Integer, db.ForeignKey('exam.id'), nullable=False)
    student_id=db.Column(db.Integer, db.ForeignKey('student.id'), nullable=False); subject=db.Column(db.String(80), nullable=False)
    marks=db.Column(db.Float, nullable=False); grade=db.Column(db.String(2), nullable=False); points=db.Column(db.Integer, nullable=False)
    __table_args__=(db.UniqueConstraint('exam_id','student_id','subject', name='uq_result_subject'),)

# Official NECTA ranges from its Total Point Grading System notice.
def grade_mark(mark, form):
    if form == 6:
        bands=[(80,'A',1),(70,'B',2),(60,'C',3),(50,'D',4),(40,'E',5),(35,'S',6),(0,'F',7)]
    else:
        bands=[(75,'A',1),(65,'B',2),(45,'C',3),(30,'D',4),(0,'F',5)]
    for minimum, grade, point in bands:
        if mark >= minimum: return grade, point
    return 'F', (7 if form == 6 else 5)

def division_for(results, form):
    # NECTA national division bands apply to FTNA/Form II, CSEE/Form IV and ACSEE/Form VI only.
    if form not in (2,4,6): return 'Internal assessment', None
    required=3 if form==6 else 7
    if len(results)<required: return 'N/A (subjects < '+str(required)+')', None
    # Use the lowest points among the required subjects (best performance), as the system is total-point based.
    total=sum(sorted([r.points for r in results])[:required])
    if form==6: ranges=[(9,'I'),(12,'II'),(17,'III'),(19,'IV'),(21,'0')]
    else: ranges=[(17,'I'),(21,'II'),(25,'III'),(33,'IV'),(35,'0')]
    for ceiling, div in ranges:
        if total<=ceiling: return div,total
    return '0',total

def login_required(role=None):
    def deco(fn):
        @wraps(fn)
        def wrapped(*args,**kwargs):
            if not session.get('user_id'): return redirect(url_for('login'))
            if role and session.get('role')!=role: abort(403)
            return fn(*args,**kwargs)
        return wrapped
    return deco

@app.context_processor
def inject_globals(): return {'school':'Hassan Khamis Hafidh Secondary School','short_name':'HASSAN KHAMIS HAFIDH'}

@app.route('/')
def home():
    exams=Exam.query.filter_by(published=True).order_by(Exam.year.desc()).limit(6).all()
    return render_template('home.html', exams=exams)

@app.route('/login', methods=['GET','POST'])
def login():
    if request.method=='POST':
        u=User.query.filter_by(username=request.form.get('username','').strip()).first()
        if u and check_password_hash(u.password_hash, request.form.get('password','')):
            session.clear(); session['user_id']=u.id; session['username']=u.username; session['role']=u.role; session['student_id']=u.student_id
            return redirect(url_for('admin_dashboard' if u.role=='admin' else 'student_dashboard'))
        flash('Username au password si sahihi.','danger')
    return render_template('login.html')

@app.route('/logout')
def logout(): session.clear(); return redirect(url_for('home'))

@app.route('/admin')
@login_required('admin')
def admin_dashboard():
    return render_template('admin.html', students=Student.query.count(), exams=Exam.query.count(), results=Result.query.count(), recent=Exam.query.order_by(Exam.created_at.desc()).limit(8).all())

@app.route('/admin/students', methods=['GET','POST'])
@login_required('admin')
def students():
    if request.method=='POST':
        no=request.form['exam_no'].strip().upper(); name=request.form['full_name'].strip(); form=int(request.form['form'])
        if Student.query.filter_by(exam_no=no).first(): flash('Namba ya mtihani tayari ipo.','danger')
        else: db.session.add(Student(exam_no=no,full_name=name,form=form,stream=request.form.get('stream',''))); db.session.commit(); flash('Mwanafunzi ameongezwa.','success')
        return redirect(url_for('students'))
    q=request.args.get('q','').strip(); query=Student.query
    if q: query=query.filter((Student.full_name.ilike(f'%{q}%')) | (Student.exam_no.ilike(f'%{q}%')))
    return render_template('students.html', students=query.order_by(Student.form,Student.full_name).limit(300).all())

@app.route('/admin/exams', methods=['GET','POST'])
@login_required('admin')
def exams():
    if request.method=='POST':
        e=Exam(title=request.form['title'].strip(),year=int(request.form['year']),form=int(request.form['form']),exam_type=request.form['exam_type'])
        db.session.add(e); db.session.commit(); flash('Mtihani umeundwa. Sasa pakia Excel ya matokeo.','success'); return redirect(url_for('import_excel', exam_id=e.id))
    return render_template('exams.html', exams=Exam.query.order_by(Exam.year.desc()).all())

@app.route('/admin/exams/<int:exam_id>/import', methods=['GET','POST'])
@login_required('admin')
def import_excel(exam_id):
    exam=Exam.query.get_or_404(exam_id)
    if request.method=='POST':
        f=request.files.get('file')
        if not f or not f.filename.lower().endswith(('.xlsx','.xlsm')): flash('Tumia Excel .xlsx au .xlsm.','danger'); return redirect(request.url)
        try:
            import pandas as pd
            frame=pd.read_excel(f).fillna('')
            frame.columns=[str(c).strip() for c in frame.columns]
            required={'Exam No','Student Name'}
            if not required.issubset(set(frame.columns)): raise ValueError('Excel lazima iwe na columns: Exam No, Student Name, kisha masomo kama BIO, CHEM, PHY.')
            subjects=[c for c in frame.columns if c not in ('Exam No','Student Name','Form','Stream')]
            if not subjects: raise ValueError('Hakuna column za masomo zilizopatikana.')
            count=0
            for _,row in frame.iterrows():
                no=str(row['Exam No']).strip().upper(); name=str(row['Student Name']).strip()
                if not no or not name: continue
                st=Student.query.filter_by(exam_no=no).first()
                if not st:
                    st=Student(exam_no=no,full_name=name,form=exam.form,stream=str(row.get('Stream',''))); db.session.add(st); db.session.flush()
                else: st.full_name=name; st.form=exam.form
                for sub in subjects:
                    raw=row[sub]
                    if raw=='': continue
                    try: mark=float(raw)
                    except: continue
                    if not 0<=mark<=100: raise ValueError(f'Marks ya {no} katika {sub} lazima iwe 0 hadi 100.')
                    g,p=grade_mark(mark,exam.form)
                    old=Result.query.filter_by(exam_id=exam.id,student_id=st.id,subject=str(sub).strip()).first()
                    if old: old.marks=mark; old.grade=g; old.points=p
                    else: db.session.add(Result(exam_id=exam.id,student_id=st.id,subject=str(sub).strip(),marks=mark,grade=g,points=p))
                count+=1
            db.session.commit(); flash(f'Excel imeingizwa. Wanafunzi {count} wamechakatwa.','success'); return redirect(url_for('exam_results',exam_id=exam.id))
        except Exception as ex: db.session.rollback(); flash('Imeshindikana kusoma Excel: '+str(ex),'danger')
    return render_template('import.html',exam=exam)

@app.route('/admin/exams/<int:exam_id>/results')
@login_required('admin')
def exam_results(exam_id):
    exam=Exam.query.get_or_404(exam_id)
    students=Student.query.filter_by(form=exam.form).order_by(Student.full_name).all(); rows=[]
    for st in students:
        rs=Result.query.filter_by(exam_id=exam.id,student_id=st.id).all()
        if rs:
            div,total=division_for(rs,exam.form); rows.append({'student':st,'results':rs,'division':div,'points':total,'average':sum(r.marks for r in rs)/len(rs)})
    return render_template('exam_results.html',exam=exam,rows=rows)

@app.route('/admin/exams/<int:exam_id>/publish', methods=['POST'])
@login_required('admin')
def publish(exam_id):
    e=Exam.query.get_or_404(exam_id); e.published=not e.published; db.session.commit(); flash('Hali ya uchapishaji imebadilishwa.','success'); return redirect(url_for('exam_results',exam_id=e.id))

@app.route('/admin/settings', methods=['GET','POST'])
@login_required('admin')
def settings():
    user=User.query.get(session['user_id'])
    if request.method=='POST':
        newname=request.form['username'].strip(); old=request.form['current_password']; newpass=request.form['new_password']
        if not check_password_hash(user.password_hash,old): flash('Password ya sasa si sahihi.','danger')
        elif User.query.filter(User.username==newname,User.id!=user.id).first(): flash('Username tayari inatumika.','danger')
        elif newpass and len(newpass)<8: flash('Password mpya iwe na angalau herufi 8.','danger')
        else:
            user.username=newname
            if newpass: user.password_hash=generate_password_hash(newpass)
            db.session.commit(); session['username']=newname; flash('Taarifa za akaunti zimebadilishwa.','success')
    return render_template('settings.html')

@app.route('/register', methods=['GET','POST'])
def register():
    if request.method=='POST':
        name=request.form['full_name'].strip(); no=request.form['exam_no'].strip().upper(); password=request.form['password']
        st=Student.query.filter_by(exam_no=no).first()
        if not st or st.full_name.lower()!=name.lower(): flash('Taarifa hazijathibitishwa. Hakikisha jina na namba ya mtihani vinalingana na rekodi za shule.','danger')
        elif User.query.filter_by(student_id=st.id).first(): flash('Akaunti ya mwanafunzi huyu tayari imesajiliwa.','danger')
        elif len(password)<8: flash('Password iwe na angalau herufi 8.','danger')
        else:
            uname=no
            if User.query.filter_by(username=uname).first(): flash('Akaunti tayari ipo.','danger')
            else:
                u=User(username=uname,password_hash=generate_password_hash(password),role='student',student_id=st.id); db.session.add(u); db.session.commit(); flash('Usajili umefanikiwa. Ingia kwa namba yako ya mtihani na password uliyochagua.','success'); return redirect(url_for('login'))
    return render_template('register.html')

@app.route('/student')
@login_required('student')
def student_dashboard():
    st=Student.query.get_or_404(session['student_id'])
    exams=Exam.query.filter_by(form=st.form,published=True).order_by(Exam.year.desc()).all(); data=[]
    for e in exams:
        rs=Result.query.filter_by(exam_id=e.id,student_id=st.id).all()
        if rs:
            div,total=division_for(rs,e.form); data.append({'exam':e,'results':rs,'division':div,'points':total,'average':sum(r.marks for r in rs)/len(rs)})
    return render_template('student.html',student=st,data=data)

@app.route('/student/report/<int:exam_id>.pdf')
@login_required('student')
def student_pdf(exam_id):
    e=Exam.query.filter_by(id=exam_id,published=True).first_or_404(); st=Student.query.get_or_404(session['student_id'])
    if st.form!=e.form: abort(403)
    rs=Result.query.filter_by(exam_id=e.id,student_id=st.id).order_by(Result.subject).all()
    if not rs: abort(404)
    div,total=division_for(rs,e.form); buf=io.BytesIO(); doc=SimpleDocTemplate(buf,pagesize=A4,rightMargin=38,leftMargin=38,topMargin=38,bottomMargin=38)
    styles=getSampleStyleSheet(); story=[Paragraph(school,styles['Title']),Paragraph('STUDENT ACADEMIC REPORT',styles['Heading2']),Spacer(1,12)]
    story += [Paragraph(f'<b>Student:</b> {st.full_name} &nbsp;&nbsp; <b>Exam No:</b> {st.exam_no}',styles['Normal']),Paragraph(f'<b>Class:</b> Form {st.form} &nbsp;&nbsp; <b>Examination:</b> {e.title} ({e.year})',styles['Normal']),Spacer(1,14)]
    data=[['Subject','Marks','Grade','Points']]+[[r.subject,f'{r.marks:g}',r.grade,str(r.points)] for r in rs]
    t=Table(data,colWidths=[245,75,75,75]); t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#123B70')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.4,colors.grey),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#EEF4FB')]),('PADDING',(0,0),(-1,-1),8)])); story += [t,Spacer(1,14),Paragraph(f'<b>Average:</b> {sum(r.marks for r in rs)/len(rs):.2f}% &nbsp;&nbsp; <b>Division:</b> {div} &nbsp;&nbsp; <b>Total points:</b> {total if total is not None else "N/A"}',styles['Normal']),Spacer(1,35),Paragraph('Class Teacher: ____________________ &nbsp;&nbsp;&nbsp; Head of School: ____________________',styles['Normal'])]
    doc.build(story); buf.seek(0); return send_file(buf,as_attachment=True,download_name=f'{st.exam_no}_{e.year}_report.pdf',mimetype='application/pdf')

@app.route('/health')
def health(): return {'status':'ok','database':'configured'},200

with app.app_context():
    db.create_all()
    if not User.query.filter_by(role='admin').first():
        db.session.add(User(username=os.environ.get('ADMIN_USERNAME','admin'),password_hash=generate_password_hash(os.environ.get('ADMIN_PASSWORD','1234')),role='admin')); db.session.commit()

if __name__=='__main__': app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=False)
