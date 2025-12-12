# On production, if we have scale lets switch to production ready database like postgreSQL
import sqlite3
import datetime
from flask import Flask, request, jsonify, g

# Lets add observability to each endpoint
# Have decorators which measures - throughput, aailability and latency for each endopint
# Have monitors and alerts on availability, latency from SLO based on the prd

# Move to the db.py
DATABASE = 'todos.db'
app = Flask(__name__, static_folder='public', static_url_path='')

@app.route('/')
def index():
    return app.send_static_file('index.html')

# Lets add unit test cases for each implementation
# integrations test
# In db.py we should abstract the DB implementation so that
# we can switch to in-memory instead of postgres for integration


# Can we please move it to different file as a good practice db.py
# Can we please look into if the create table is part of a migration script so that we do not 
# create table during runtime
# Can we also have typing for the return type of this function
# What do you think about moving DB to a class
"""
class DB:
    def __init__(self):
        # initialze db connection

    def insert():
        pass
        
    ...
"""
def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row

    # Can we please also have an update file as a good practise for debugability
    # Its a good practise to switch to boolen for true / false and also save memory
    # Lets consider if the id is integer or UUID based on the scale refered in the PRD
    # Can you please provide what is the text size in the PRD so that we can switch to text blob or some other means like S3
    # Can we please add timeout to the connections to that they are not hanging for a long time
    db.execute("""
               CREATE TABLE IF NOT EXISTS todos (
                     id INTEGER PRIMARY KEY AUTOINCREMENT,
                     title TEXT NOT NULL,
                     completed INTEGER NOT NULL DEFAULT 0,
                     created_at TEXT NOT NULL
                   )
               """)
    db.commit()
    return db

# Can we please break int into two functions (fetch_tasks, create_task)
"""
from typing import List, Dict, Any

Row = Dict[str, Any]

def fetch_tasks('/api/tasks', methods=['GET', 'POST']) -> List[Row]:
    pass
    
similarly for the create

"""


# Can we please add typing like
@app.route('/api/tasks', methods=['GET', 'POST'])
def handle_tasks():
    db = get_db()
    if request.method == 'POST':
        data = request.get_json()
        if not data or 'title' not in data:
            return jsonify({'error': 'Title is required'}), 400

        title = data['title']
        # strip the title of prefix and suffix spaces
        # if title is empty return back error 400

        # Please use default datatime from db
        # datetime on server and db are different so lets use database
        created_at = datetime.datetime.now().isoformat()

        # Can we please move the db insert into the DB file
        # the function should return task_id
        cursor = db.execute(
            'INSERT INTO todos (title, created_at) VALUES (?, ?)',
            (title, created_at)
        )
        db.commit()
        
        return jsonify({
            'id': cursor.lastrowid,
            'title': title,
            'completed': 0,
            'created_at': created_at
        }), 201

    else:
        # Use read replica in the db.py for this query to handle scale
        # Can we please implement paging and ur cursor based paging instead of offset to reduce load on the db
        cursor = db.execute('SELECT id, title, completed, created_at FROM todos ORDER BY created_at DESC')
        tasks = [dict(row) for row in cursor.fetchall()]
        return jsonify(tasks)

# Similarly switch to two different functions
# Can we please add versioning to the apis at all the implemenetations
@app.route('/api/tasks/<int:task_id>', methods=['PATCH', 'DELETE'])
# Add typing for parameter
def handle_task(task_id):
    db = get_db()
    if request.method == 'PATCH':
        data = request.get_json()
        if 'completed' not in data:
            # Good practise to retunrn the id in the response as well
            return jsonify({'error': 'Missing "completed" field'}), 400
        
        # Convert boolean to integer (1 for true, 0 for false)

        # Can please add functions like task_completed and task_marked_as_todo to 
        # abstract and make it more readable
        completed = 1 if data['completed'] else 0
        
        # Please refer to the comment in the def get_db to migrate this file
        # for readability and single responsibility and also testability
        # As the default isolation level : repeatable read we should handle the failure and retry 
        # Have retries on Seriazable Error
        # Lets do retries 3 with some expoentual back off in 10ms
        db.execute(
            'UPDATE todos SET completed = ? WHERE id = ?',
            (completed, task_id)
        )

        # Can we please handle error in updating the database and prevent
        # db errors from being returned and provide more user friendly errors
        # For all the db operations . [Comment A]
        db.commit()
        # Move all the static string into a global variable to allow modification at a centralized place
        # similarly at other places
        return jsonify({'message': 'Task updated successfully'})

    elif request.method == 'DELETE':
        # Error handling comment. Please refer to Comment A
        # Lets discuss about hard delete and soft delete. (discussion on slack)
        # if soft delete, lets also add deleted_at
        db.execute('DELETE FROM todos WHERE id = ?', (task_id,))
        db.commit()
        return jsonify({'message': 'Task deleted successfully'})

if __name__ == '__main__':
    # On prod we shouldnt be running debug mode
    app.run(debug=True, port=3000)