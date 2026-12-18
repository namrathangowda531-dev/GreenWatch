import os, sqlite3, secrets, json
from datetime import datetime
from functools import wraps
from flask import Flask, request, jsonify, session, g, send_from_directory
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE=os.path.abspath(os.path.dirname(__file__)); DATA_DIR=os.environ.get('GREENWATCH_DATA_DIR',BASE); os.makedirs(DATA_DIR,exist_ok=True); DB=os.path.join(DATA_DIR,'greenwatch.db'); UP=os.path.join(DATA_DIR,'uploads')
os.makedirs(UP,exist_ok=True)
app=Flask(__name__); app.secret_key=os.environ.get('GREENWATCH_SECRET','dev-only-change-this-secret'); app.config['MAX_CONTENT_LENGTH']=5*1024*1024; app.config['SESSION_COOKIE_SECURE']=os.environ.get('RENDER')=='true'; app.config['SESSION_COOKIE_HTTPONLY']=True; app.config['SESSION_COOKIE_SAMESITE']='Lax'

def db():
    if 'db' not in g:
        g.db=sqlite3.connect(DB); g.db.row_factory=sqlite3.Row; g.db.execute('PRAGMA foreign_keys=ON')
    return g.db
@app.teardown_appcontext
def close_db(e=None):
    x=g.pop('db',None)
    if x: x.close()
def now(): return datetime.now().isoformat(timespec='seconds')
def init_db():
    c=sqlite3.connect(DB); c.execute('PRAGMA foreign_keys=ON')
    c.executescript('''
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY AUTOINCREMENT,full_name TEXT NOT NULL,email TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL,role TEXT NOT NULL CHECK(role IN ('admin','citizen','worker')),phone TEXT,skills TEXT,active INTEGER DEFAULT 1,created_at TEXT DEFAULT CURRENT_TIMESTAMP);
    CREATE TABLE IF NOT EXISTS parks(id INTEGER PRIMARY KEY AUTOINCREMENT,name TEXT UNIQUE NOT NULL,area TEXT NOT NULL,ward TEXT,latitude REAL NOT NULL,longitude REAL NOT NULL,description TEXT,opening_hours TEXT DEFAULT '5:00 AM – 10:00 PM');
    CREATE TABLE IF NOT EXISTS park_zones(id INTEGER PRIMARY KEY AUTOINCREMENT,park_id INTEGER NOT NULL,name TEXT NOT NULL,zone_type TEXT NOT NULL,description TEXT,latitude REAL NOT NULL,longitude REAL NOT NULL,polygon TEXT,FOREIGN KEY(park_id) REFERENCES parks(id),UNIQUE(park_id,name));
    CREATE TABLE IF NOT EXISTS complaints(id INTEGER PRIMARY KEY AUTOINCREMENT,ticket_no TEXT UNIQUE NOT NULL,citizen_id INTEGER NOT NULL,park_id INTEGER NOT NULL,park_zone_id INTEGER NOT NULL,title TEXT NOT NULL,category TEXT NOT NULL,description TEXT NOT NULL,image_filename TEXT,severity TEXT DEFAULT 'Medium',priority TEXT DEFAULT 'Medium',priority_score INTEGER DEFAULT 45,status TEXT DEFAULT 'Pending',assigned_worker_id INTEGER,created_at TEXT NOT NULL,updated_at TEXT NOT NULL,resolved_at TEXT,completion_notes TEXT,FOREIGN KEY(citizen_id) REFERENCES users(id),FOREIGN KEY(park_id) REFERENCES parks(id),FOREIGN KEY(park_zone_id) REFERENCES park_zones(id),FOREIGN KEY(assigned_worker_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS votes(id INTEGER PRIMARY KEY AUTOINCREMENT,complaint_id INTEGER NOT NULL,user_id INTEGER NOT NULL,created_at TEXT NOT NULL,UNIQUE(complaint_id,user_id),FOREIGN KEY(complaint_id) REFERENCES complaints(id) ON DELETE CASCADE,FOREIGN KEY(user_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY AUTOINCREMENT,user_id INTEGER NOT NULL,title TEXT NOT NULL,message TEXT NOT NULL,kind TEXT DEFAULT 'info',read_at TEXT,created_at TEXT NOT NULL,FOREIGN KEY(user_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS park_ratings(id INTEGER PRIMARY KEY AUTOINCREMENT,park_id INTEGER NOT NULL,user_id INTEGER NOT NULL,cleanliness INTEGER NOT NULL,greenery INTEGER NOT NULL,facilities INTEGER NOT NULL,safety INTEGER NOT NULL,comments TEXT,created_at TEXT NOT NULL,FOREIGN KEY(park_id) REFERENCES parks(id),FOREIGN KEY(user_id) REFERENCES users(id),UNIQUE(park_id,user_id));
    CREATE TABLE IF NOT EXISTS inspections(id INTEGER PRIMARY KEY AUTOINCREMENT,park_id INTEGER NOT NULL,user_id INTEGER NOT NULL,activity TEXT NOT NULL,condition TEXT NOT NULL,notes TEXT,photo TEXT,created_at TEXT NOT NULL,FOREIGN KEY(park_id) REFERENCES parks(id),FOREIGN KEY(user_id) REFERENCES users(id));
    CREATE TABLE IF NOT EXISTS facilities(id INTEGER PRIMARY KEY AUTOINCREMENT,park_id INTEGER NOT NULL,park_zone_id INTEGER,name TEXT NOT NULL,facility_type TEXT NOT NULL,condition TEXT DEFAULT 'Good',notes TEXT,FOREIGN KEY(park_id) REFERENCES parks(id),FOREIGN KEY(park_zone_id) REFERENCES park_zones(id));
    CREATE TABLE IF NOT EXISTS activity_log(id INTEGER PRIMARY KEY AUTOINCREMENT,complaint_id INTEGER NOT NULL,actor_id INTEGER NOT NULL,action TEXT NOT NULL,details TEXT,created_at TEXT NOT NULL,FOREIGN KEY(complaint_id) REFERENCES complaints(id),FOREIGN KEY(actor_id) REFERENCES users(id));
    ''')
    parks=[('Cubbon Park','Sampangi Rama Nagara','Shivajinagar',12.97635,77.59293,'Historic central Bengaluru urban park.'),('Lalbagh Botanical Garden','Mavalli','Basavanagudi',12.9507,77.5848,'Botanical garden with walking paths and lawns.'),('Jayaprakash Narayan Park','Mathikere','Yeshwanthpur',13.0327,77.5586,'Large neighbourhood park with walking areas.'),('Freedom Park','Gandhi Nagar','Gandhi Nagar',12.9767,77.5813,'Public park and open recreation space.'),('Indiranagar Tree Park','Indiranagar','C V Raman Nagar',12.9784,77.6408,'Neighbourhood green space.')]
    for a in parks:c.execute('INSERT OR IGNORE INTO parks(name,area,ward,latitude,longitude,description) VALUES(?,?,?,?,?,?)',a)
    # illustrative zone markers/outline polygons for project demonstration, not official surveyed boundaries
    for park in c.execute('SELECT id,latitude,longitude FROM parks').fetchall():
        pid,lat,lon=park
        zones=[('Walking track','Walking',lat+0.00045,lon-0.00015),('Kids play area','Play',lat-0.00010,lon+0.00038),('Lawn & garden','Greenery',lat-0.00042,lon-0.00020),('Amenities & seating','Amenities',lat+0.00008,lon-0.00042)]
        for nm,typ,la,lo in zones:
            c.execute('INSERT OR IGNORE INTO park_zones(park_id,name,zone_type,description,latitude,longitude) VALUES(?,?,?,?,?,?)',(pid,nm,typ,'Illustrative mapped park zone',la,lo))
    if c.execute('SELECT COUNT(*) FROM users').fetchone()[0]==0:
        c.execute('INSERT INTO users(full_name,email,password_hash,role) VALUES(?,?,?,?)',('GreenWatch Admin','admin@greenwatch.local',generate_password_hash('Admin@123'),'admin'))
        workers=[('Ravi Kumar','ravi@greenwatch.local','cleaning,waste'),('Meena S','meena@greenwatch.local','electrical,lighting'),('Arun P','arun@greenwatch.local','gardening,greenery'),('Kavya R','kavya@greenwatch.local','playground,amenities')]
        for n,e,s in workers:c.execute('INSERT INTO users(full_name,email,password_hash,role,skills) VALUES(?,?,?,?,?)',(n,e,generate_password_hash('Worker@123'),'worker',s))
    if c.execute('SELECT COUNT(*) FROM facilities').fetchone()[0]==0:
        for park in c.execute('SELECT id FROM parks').fetchall():
            pid=park[0]; zs=c.execute('SELECT id FROM park_zones WHERE park_id=?',(pid,)).fetchall()
            for nm,typ,z in [('Walking path','Pathway',zs[0][0]),('Play equipment','Playground',zs[1][0]),('Park lights','Lighting',zs[3][0]),('Waste bins','Waste',zs[3][0])]:c.execute('INSERT INTO facilities(park_id,park_zone_id,name,facility_type) VALUES(?,?,?,?)',(pid,z,nm,typ))
    c.commit();c.close()
init_db()
# Safe additive migration for an existing GreenWatch database.
with sqlite3.connect(DB) as _m:
    _cols={r[1] for r in _m.execute('PRAGMA table_info(complaints)')}
    if 'completion_notes' not in _cols: _m.execute('ALTER TABLE complaints ADD COLUMN completion_notes TEXT')

def user():
    if not session.get('uid'):return None
    return db().execute('SELECT id,full_name,email,role,phone,skills FROM users WHERE id=? AND active=1',(session['uid'],)).fetchone()
def auth(fn):
    @wraps(fn)
    def w(*a,**k):
        if not user():return jsonify(error='Please sign in'),401
        return fn(*a,**k)
    return w
def roles(*rs):
    def d(fn):
        @wraps(fn)
        @auth
        def w(*a,**k):
            if user()['role'] not in rs:return jsonify(error='Not permitted for this role'),403
            return fn(*a,**k)
        return w
    return d
def D(r):return dict(r) if r else None
def notify(uid,title,msg,kind='info'):
    if uid:db().execute('INSERT INTO notifications(user_id,title,message,kind,created_at) VALUES(?,?,?,?,?)',(uid,title,msg,kind,now()))
def ticket():return 'GW-'+datetime.now().strftime('%y%m%d')+'-'+secrets.token_hex(2).upper()
def priority(sev,txt,repeats=0,waiting=0):
    # GreenWatch proposal from the project presentation: 40% safety, 30% severity,
    # 20% repeat reports and 10% waiting time; each factor is rated 0..5.
    t=txt.lower(); safety=5 if any(x in t for x in ['danger','unsafe','electric','wire','injury','broken swing']) else 1
    severity={'Low':1,'Medium':2.5,'High':4,'Critical':5}.get(sev,2.5)
    repeat=min(5,max(0,repeats)); waiting=min(5,max(0,waiting))
    score=round((.40*safety+.30*severity+.20*repeat+.10*waiting)*20)
    return score,('Critical' if score>=80 else 'High' if score>=65 else 'Medium' if score>=40 else 'Low')
def worker_for(category,zone_id):
    key='cleaning' if any(x in category.lower() for x in ['waste','clean','garbage']) else 'electrical' if any(x in category.lower() for x in ['light','electric']) else 'playground' if 'play' in category.lower() else 'gardening' if any(x in category.lower() for x in ['tree','green','plant','lawn','water']) else 'amenities'
    rows=db().execute("SELECT u.id,u.skills,(SELECT COUNT(*) FROM complaints c WHERE c.assigned_worker_id=u.id AND c.status IN ('Assigned','In Progress')) load FROM users u WHERE u.role='worker' AND u.active=1 ORDER BY load,u.id").fetchall()
    for r in rows:
        if key in (r['skills'] or '').lower():return r['id']
    return rows[0]['id'] if rows else None

@app.get('/api/health')
def health():db().execute('SELECT 1');return jsonify(status='ok',database='connected')
@app.post('/api/auth/register')
def register():
    x=request.get_json(silent=True) or {};name=str(x.get('full_name','')).strip();email=str(x.get('email','')).strip().lower();pw=str(x.get('password',''))
    if len(name)<2 or '@' not in email or len(pw)<8:return jsonify(error='Enter a valid name, email and password (8+ characters)'),400
    try:
        cur=db().execute('INSERT INTO users(full_name,email,password_hash,role,phone) VALUES(?,?,?,?,?)',(name,email,generate_password_hash(pw),'citizen',x.get('phone','')));db().commit();session['uid']=cur.lastrowid
        return jsonify(user=D(db().execute('SELECT id,full_name,email,role FROM users WHERE id=?',(cur.lastrowid,)).fetchone())),201
    except sqlite3.IntegrityError:return jsonify(error='Email already registered'),409
@app.post('/api/auth/login')
def login():
    x=request.get_json(silent=True) or {};u=db().execute('SELECT * FROM users WHERE email=? AND active=1',(str(x.get('email','')).lower(),)).fetchone()
    if not u or not check_password_hash(u['password_hash'],str(x.get('password',''))):return jsonify(error='Invalid email or password'),401
    if x.get('role') and x['role']!=u['role']:return jsonify(error=f'This account is not registered as {x["role"]}'),403
    session.clear();session['uid']=u['id'];return jsonify(user=D(db().execute('SELECT id,full_name,email,role FROM users WHERE id=?',(u['id'],)).fetchone()))
@app.post('/api/auth/logout')
def logout():session.clear();return jsonify(message='Signed out')
@app.get('/api/auth/me')
@auth
def me():return jsonify(user=D(user()))
@app.get('/api/parks')
def parks():
    rows=db().execute('''SELECT p.*,(SELECT ROUND(AVG((cleanliness+greenery+facilities+safety)/4.0),1) FROM park_ratings r WHERE r.park_id=p.id) rating,(SELECT COUNT(*) FROM complaints c WHERE c.park_id=p.id AND c.status!='Resolved') open_issues FROM parks p ORDER BY p.name''').fetchall();return jsonify(parks=[D(r) for r in rows])
@app.get('/api/parks/<int:pid>')
def park_detail(pid):
    p=db().execute('SELECT * FROM parks WHERE id=?',(pid,)).fetchone()
    if not p:return jsonify(error='Park not found'),404
    zones=db().execute('SELECT * FROM park_zones WHERE park_id=?',(pid,)).fetchall();fac=db().execute('SELECT f.*,z.name zone_name FROM facilities f LEFT JOIN park_zones z ON z.id=f.park_zone_id WHERE f.park_id=?',(pid,)).fetchall()
    ratings=db().execute('SELECT ROUND(AVG(cleanliness),1) cleanliness,ROUND(AVG(greenery),1) greenery,ROUND(AVG(facilities),1) facilities,ROUND(AVG(safety),1) safety,COUNT(*) reviews FROM park_ratings WHERE park_id=?',(pid,)).fetchone()
    return jsonify(park=D(p),zones=[D(z) for z in zones],facilities=[D(f) for f in fac],ratings=D(ratings))
@app.get('/api/dashboard')
@auth
def dashboard():
    u=user();role=u['role'];dbx=db()
    where='';args=[]
    if role=='worker':where='WHERE c.assigned_worker_id=?';args=[u['id']]
    # Citizens see the community board, not just their own reports.
    rows=dbx.execute(f'''SELECT c.*,p.name park_name,z.name zone_name,w.full_name worker_name,cu.full_name citizen_name,(SELECT COUNT(*) FROM votes v WHERE v.complaint_id=c.id) votes,EXISTS(SELECT 1 FROM votes v WHERE v.complaint_id=c.id AND v.user_id=?) voted FROM complaints c JOIN parks p ON p.id=c.park_id JOIN park_zones z ON z.id=c.park_zone_id JOIN users cu ON cu.id=c.citizen_id LEFT JOIN users w ON w.id=c.assigned_worker_id {where} ORDER BY CASE c.priority WHEN 'Critical' THEN 1 WHEN 'High' THEN 2 WHEN 'Medium' THEN 3 ELSE 4 END,c.created_at DESC''',([u['id']]+args)).fetchall()
    counts={'total':len(rows),'pending':sum(r['status']=='Pending' for r in rows),'active':sum(r['status'] in ('Assigned','In Progress') for r in rows),'resolved':sum(r['status']=='Resolved' for r in rows)}
    workers=[D(r) for r in dbx.execute("SELECT id,full_name,skills,(SELECT COUNT(*) FROM complaints c WHERE c.assigned_worker_id=users.id AND c.status IN ('Assigned','In Progress')) active_tasks FROM users WHERE role='worker' AND active=1") ] if role=='admin' else []
    notifications=[D(r) for r in dbx.execute('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 20',(u['id'],))]
    inspections=[D(r) for r in dbx.execute('SELECT i.*,p.name park_name,u.full_name inspector FROM inspections i JOIN parks p ON p.id=i.park_id JOIN users u ON u.id=i.user_id ORDER BY i.id DESC LIMIT 15')]
    return jsonify(user=D(u),counts=counts,complaints=[D(r) for r in rows],parks=[D(r) for r in dbx.execute('SELECT * FROM parks ORDER BY name')],workers=workers,notifications=notifications,inspections=inspections)
@app.post('/api/complaints')
@roles('citizen','admin')
def create_complaint():
    x=request.form if request.form else (request.get_json(silent=True) or {});title=str(x.get('title','')).strip();desc=str(x.get('description','')).strip();pid=x.get('park_id');zid=x.get('park_zone_id');sev=x.get('severity','Medium');cat=x.get('category','Other')
    if not title or not desc or not str(pid or '').isdigit() or not str(zid or '').isdigit():return jsonify(error='Select a park and zone, and enter title and description'),400
    if not db().execute('SELECT id FROM park_zones WHERE id=? AND park_id=?',(int(zid),int(pid))).fetchone():return jsonify(error='Zone does not belong to selected park'),400
    if sev not in ('Low','Medium','High','Critical'):return jsonify(error='Invalid severity'),400
    image=request.files.get('image') if request.files else None;filename=None
    if image and image.filename:
        ext=image.filename.rsplit('.',1)[-1].lower()
        if ext not in ('png','jpg','jpeg','webp'):return jsonify(error='Image must be JPG, PNG or WEBP'),400
        filename=secrets.token_hex(10)+'.'+ext;image.save(os.path.join(UP,filename))
    repeats=db().execute('SELECT COUNT(*) FROM complaints WHERE park_id=? AND park_zone_id=? AND category=?',(int(pid),int(zid),cat)).fetchone()[0];score,level=priority(sev,title+' '+desc,repeats,0);wid=worker_for(cat,int(zid));status='Assigned' if wid else 'Pending';t=ticket();stamp=now()
    cur=db().execute('INSERT INTO complaints(ticket_no,citizen_id,park_id,park_zone_id,title,category,description,image_filename,severity,priority,priority_score,status,assigned_worker_id,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(t,user()['id'],int(pid),int(zid),title,cat,desc,filename,sev,level,score,status,wid,stamp,stamp));db().commit();cid=cur.lastrowid
    if wid:notify(wid,'New task assigned',f'{t}: {title} at '+db().execute('SELECT name FROM parks WHERE id=?',(pid,)).fetchone()[0],'task')
    for admin in db().execute("SELECT id FROM users WHERE role='admin'").fetchall():notify(admin,'New park complaint',f'{t}: {title}','complaint')
    db().commit();return jsonify(message='Complaint created and worker assigned' if wid else 'Complaint created; awaiting assignment',id=cid,ticket_no=t,priority=level,priority_score=score,assigned_worker_id=wid),201
@app.post('/api/complaints/<int:cid>/vote')
@roles('citizen')
def vote(cid):
    c=db().execute('SELECT id,citizen_id FROM complaints WHERE id=?',(cid,)).fetchone()
    if not c:return jsonify(error='Complaint not found'),404
    if c['citizen_id']==user()['id']:return jsonify(error='You cannot vote for your own report'),400
    try:db().execute('INSERT INTO votes(complaint_id,user_id,created_at) VALUES(?,?,?)',(cid,user()['id'],now()));db().commit();return jsonify(message='Your support was added'),201
    except sqlite3.IntegrityError:return jsonify(error='You have already supported this issue'),409
@app.post('/api/parks/<int:pid>/ratings')
@roles('citizen')
def rate(pid):
    x=request.get_json(silent=True) or {};vals=[x.get(k) for k in ('cleanliness','greenery','facilities','safety')]
    if not db().execute('SELECT id FROM parks WHERE id=?',(pid,)).fetchone():return jsonify(error='Park not found'),404
    try: vals=[int(v) for v in vals]
    except: return jsonify(error='All ratings must be from 1 to 5'),400
    if any(v<1 or v>5 for v in vals):return jsonify(error='Ratings must be from 1 to 5'),400
    db().execute('INSERT INTO park_ratings(park_id,user_id,cleanliness,greenery,facilities,safety,comments,created_at) VALUES(?,?,?,?,?,?,?,?) ON CONFLICT(park_id,user_id) DO UPDATE SET cleanliness=excluded.cleanliness,greenery=excluded.greenery,facilities=excluded.facilities,safety=excluded.safety,comments=excluded.comments,created_at=excluded.created_at',(pid,user()['id'],*vals,str(x.get('comments',''))[:500],now()));db().commit();return jsonify(message='Park health rating saved')
@app.post('/api/inspections')
@roles('worker','admin','citizen')
def inspection():
    x=request.get_json(silent=True) or {};pid=x.get('park_id');activity=str(x.get('activity','')).strip();cond=x.get('condition','Good')
    if not str(pid or '').isdigit() or not activity or cond not in ('Good','Needs attention','Poor'):return jsonify(error='Provide park, activity and valid condition'),400
    db().execute('INSERT INTO inspections(park_id,user_id,activity,condition,notes,created_at) VALUES(?,?,?,?,?,?)',(int(pid),user()['id'],activity,cond,str(x.get('notes',''))[:1000],now()));db().commit();return jsonify(message='Park inspection recorded'),201
@app.patch('/api/complaints/<int:cid>')
@roles('admin','worker')
def update_complaint(cid):
    c=db().execute('SELECT * FROM complaints WHERE id=?',(cid,)).fetchone()
    if not c:return jsonify(error='Complaint not found'),404
    x=request.get_json(silent=True) or {};u=user();wid=c['assigned_worker_id'];status=x.get('status',c['status'])
    if u['role']=='worker':
        if wid!=u['id']:return jsonify(error='This task is not assigned to you'),403
        if status not in ('Assigned','In Progress','Awaiting Verification'):return jsonify(error='Workers may submit work for verification but cannot resolve it'),400
    else:
        if 'worker_id' in x:
            wid=x['worker_id'] or None
            if wid and not db().execute("SELECT id FROM users WHERE id=? AND role='worker' AND active=1",(wid,)).fetchone():return jsonify(error='Invalid worker'),400
            if wid:notify(wid,'Task assigned',f'{c["ticket_no"]}: {c["title"]}','task')
    if status not in ('Pending','Assigned','In Progress','Awaiting Verification','Rework Required','Resolved'):return jsonify(error='Invalid status'),400
    evidence=str(x.get('completion_notes','')).strip()
    if u['role']=='worker' and status=='Awaiting Verification' and not evidence:return jsonify(error='Add completion evidence before submitting for verification'),400
    db().execute('UPDATE complaints SET assigned_worker_id=?,status=?,updated_at=?,resolved_at=?,completion_notes=COALESCE(?,completion_notes) WHERE id=?',(wid,status,now(),now() if status=='Resolved' else None,evidence or None,cid))
    notify(c['citizen_id'],'Complaint update',f'{c["ticket_no"]} is now {status}','status')
    if status=='Awaiting Verification':
        for a in db().execute("SELECT id FROM users WHERE role='admin'").fetchall():notify(a['id'],'Work awaiting verification',f'{c["ticket_no"]}: {evidence}','verification')
    if status=='Rework Required' and wid:notify(wid,'Rework requested',f'{c["ticket_no"]} needs additional work','task')
    db().commit();return jsonify(message='Complaint updated')
@app.get('/api/notifications')
@auth
def notifications():return jsonify(notifications=[D(r) for r in db().execute('SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 50',(user()['id'],))])
@app.post('/api/notifications/<int:nid>/read')
@auth
def read_notification(nid):db().execute('UPDATE notifications SET read_at=? WHERE id=? AND user_id=?',(now(),nid,user()['id']));db().commit();return jsonify(message='Marked read')
@app.patch('/api/facilities/<int:fid>')
@roles('admin','worker')
def facility(fid):
    x=request.get_json(silent=True) or {};cond=x.get('condition')
    if cond not in ('Good','Needs attention','Damaged'):return jsonify(error='Invalid condition'),400
    cur=db().execute('UPDATE facilities SET condition=?,notes=? WHERE id=?',(cond,str(x.get('notes',''))[:500],fid));db().commit()
    if not cur.rowcount:return jsonify(error='Facility not found'),404
    return jsonify(message='Facility updated')
@app.get('/api/worker/tasks')
@roles('worker')
def tasks():return jsonify(tasks=[D(r) for r in db().execute('SELECT c.*,p.name park_name,z.name zone_name FROM complaints c JOIN parks p ON p.id=c.park_id JOIN park_zones z ON z.id=c.park_zone_id WHERE assigned_worker_id=? ORDER BY created_at DESC',(user()['id'],))])
@app.get('/static/uploads/<path:filename>')
def uploads(filename):return send_from_directory(UP,filename)

# Serve the production-built React app from the same origin as the Flask API.
FRONTEND_DIST=os.path.join(BASE,'frontend','dist')
@app.get('/assets/<path:filename>')
def frontend_assets(filename):return send_from_directory(os.path.join(FRONTEND_DIST,'assets'),filename)
@app.get('/',defaults={'path':''})
@app.get('/<path:path>')
def frontend(path):
    if path.startswith('api/') or path.startswith('static/uploads/'):return jsonify(error='Not found'),404
    candidate=os.path.join(FRONTEND_DIST,path)
    if path and os.path.isfile(candidate):return send_from_directory(FRONTEND_DIST,path)
    index=os.path.join(FRONTEND_DIST,'index.html')
    if os.path.isfile(index):return send_from_directory(FRONTEND_DIST,'index.html')
    return 'GreenWatch frontend has not been built. Check the deployment build command.',503

if __name__=='__main__':app.run(host='0.0.0.0',port=int(os.environ.get('PORT',5000)),debug=os.environ.get('FLASK_DEBUG')=='1')
