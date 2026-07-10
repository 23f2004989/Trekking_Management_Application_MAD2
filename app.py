import os
from flask import Flask #fruit basket container
from application.database import db #s3
from flask import current_app
app = None #Clearing off an empty spot on your shop counter and saying, "This is where my main display basket will go."

def create_app(): 
    app = Flask(__name__)#Step-by-Step Recipe titled "How to arrange a perfect Fruit Basket." then Taking a brand new basket out of the box and printing your shop’s address (__name__) on the side of it.
    app.debug = True
    app.config['SECRET_KEY'] = 'dev-secret-key-change-this-later'
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.sqlite3'#s3
    db.init_app(app)#s3
    app.app_context().push()#tells all your background helpers (like database plugins) exactly which basket they should be dropping fruits into.
    return app

app = create_app() #You execute the function. The code runs, creates your server, and stores it in the global app variable, ready to serve customers!
import application.controllers  

from flask_migrate import Migrate
migrate=Migrate(app,db)

if __name__ == '__main__': #run this app only when invoked not when imported.
    with app.app_context():
        db.create_all()
        Admin = User.query.filter_by(username='Admin_skert').first()
        if Admin is None:
            Admin = User(id='AD001', username='Admin_skert', email='admin@trek.com', password='password', phone=1234567890, type="Admin")
            db.session.add(Admin)
            db.session.commit()
    app.run()
    

#Note: when we run this app module, it will create a proxy object as current_app which we can use later in other files and it will also avoid circular import error. mapping happens at this place

