import os
from flask import Flask #fruit basket container
from application.models import Admin
from application.database import db #s3
from application.extensions import mail, redis_client, celery
from application.celery_app import init_celery
from flask import current_app as app
app = None #Clearing off an empty spot on your shop counter and saying, "This is where my main display basket will go."

def create_app(): 
    app = Flask(__name__)#Step-by-Step Recipe titled "How to arrange a perfect Fruit Basket." then Taking a brand new basket out of the box and printing your shop’s address (__name__) on the side of it.
    app.debug = True
    app.config['SECRET_KEY'] = 'dev-secret-key-change-this-later'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3'#s3

    app.config['MAIL_SERVER'] = 'smtp.gmail.com'
    app.config['MAIL_PORT'] = 587
    app.config['MAIL_USE_TLS'] = True
    app.config['MAIL_USERNAME'] = 'abhyaas1502@gmail.com'
    app.config['MAIL_PASSWORD'] = 'juugljypgurnmwgq'
    app.config['MAIL_DEFAULT_SENDER'] = 'abhyaas1502@gmail.com'

    app.config['CELERY_BROKER_URL'] = 'redis://localhost:6379/0'
    app.config['CELERY_RESULT_BACKEND'] = 'redis://localhost:6379/0'
    
    db.init_app(app)#s3
    mail.init_app(app)
    app.app_context().push()#tells all your background helpers (like database plugins) exactly which basket they should be dropping fruits into.
    return app

app = create_app() #You execute the function. The code runs, creates your server, and stores it in the global app variable, ready to serve customers!

init_celery(app)
from application import tasks
real_app = app
print("Before controllers import, app id:", id(app))

try:
    from application.controllers import *
except Exception as e:
    import traceback
    print("CONTROLLERS IMPORT FAILED:")
    traceback.print_exc()

print("After controllers import, route count:", len(list(app.url_map.iter_rules())))
app = real_app
print("After restore, route count:", len(list(app.url_map.iter_rules())))  

from flask_migrate import Migrate
migrate=Migrate(app,db)

if __name__ == '__main__': #run this app only when invoked not when imported.
    with app.app_context():
        db.create_all()
        Admin_row = UnifiedUser.query.filter_by(username='Admin_skert').first()
        if Admin_row is None:
            Admin_row = UnifiedUser(username='Admin_skert', email='admin@trek.com', phone=1234567890, role="admin")
            Admin_row.set_password('password')
            db.session.add(Admin_row)
            db.session.commit()
    print(app.url_map)
    app.run()
    

#Note: when we run this app module, it will create a proxy object as current_app which we can use later in other files and it will also avoid circular import error. mapping happens at this place

