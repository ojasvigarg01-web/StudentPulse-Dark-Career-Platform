import os, json, random, sqlite3
from datetime import datetime
from functools import wraps
from flask import Flask, render_template, request, redirect, url_for, session, flash, jsonify
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from career_data import CAREERS, ASSESSMENT_BANK

load_dotenv()
app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "change-this-secret-key")
DB = os.path.join(app.root_path, "data", "studentpulse.db")
AI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()

TOPICS = {
    "Python": ["Variables & Data Types", "Operators", "Conditions", "Loops", "Functions", "Lists & Tuples", "Dictionaries & Sets", "Strings", "File Handling", "Exception Handling", "OOP Basics", "Modules & Packages"],
    "SQL": ["Database Basics", "SELECT & WHERE", "ORDER BY & LIMIT", "Aggregate Functions", "GROUP BY & HAVING", "Joins", "Subqueries", "Views", "Constraints", "Normalization", "Indexes", "Transactions"],
    "Excel": ["Workbook Basics", "Cell References", "Basic Formulas", "IF & Logical Functions", "SUMIF & COUNTIF", "VLOOKUP & XLOOKUP", "Text Functions", "Date Functions", "Sorting & Filtering", "Pivot Tables", "Charts", "Data Cleaning"],
    "Power BI": ["Power BI Interface", "Importing Data", "Power Query", "Data Cleaning", "Data Modeling", "Relationships", "DAX Basics", "Measures & Columns", "Visualizations", "Slicers & Filters", "Dashboards", "Publishing Reports"],
    "Java": ["Java Basics", "Variables & Data Types", "Operators", "Control Statements", "Arrays", "Methods", "Classes & Objects", "Constructors", "Inheritance", "Polymorphism", "Exception Handling", "Collections"]
}
MATERIALS = [
    ("Python", "Python Beginner Notes", "A beginner-friendly guide to syntax, variables, conditions, loops, functions and collections.", "PDF-style notes"),
    ("Python", "Practice: Python Fundamentals", "Revise data types, operators, conditional statements and loops with small coding exercises.", "Practice sheet"),
    ("SQL", "SQL Query Cheat Sheet", "Learn SELECT, WHERE, ORDER BY, GROUP BY, HAVING and common aggregate functions.", "Cheat sheet"),
    ("SQL", "SQL Joins Explained", "Understand INNER, LEFT, RIGHT and FULL joins with simple table examples.", "Study notes"),
    ("Excel", "Excel Formula Handbook", "A quick reference for IF, SUMIF, COUNTIF, text functions and lookup formulas.", "Reference guide"),
    ("Excel", "Pivot Tables & Charts", "Learn how to summarize large datasets and present insights using pivot tables and charts.", "Study notes"),
    ("Power BI", "Power BI Learning Path", "Follow the workflow from importing data to cleaning, modeling, DAX and dashboard publishing.", "Learning guide"),
    ("Java", "Java OOP Notes", "Understand classes, objects, constructors, inheritance, polymorphism and encapsulation.", "Study notes")
]
QUESTION_BANK = [
("Python","Which data type stores True or False values?",["int","bool","str","list"],1,"Boolean values are stored using the bool data type."),
("Python","Which keyword is used to define a function?",["func","define","def","function"],2,"Python uses the def keyword to define a function."),
("Python","What does len([4, 7, 9]) return?",["2","3","4","9"],1,"len() returns the number of items in a collection."),
("Python","Which structure stores key-value pairs?",["List","Tuple","Dictionary","Set"],2,"A dictionary stores data as key-value pairs."),
("Python","Which loop is commonly used to iterate over a sequence?",["for","switch","do","case"],0,"A for loop iterates over items in a sequence."),
("SQL","Which SQL command retrieves data from a table?",["GET","SELECT","OPEN","FETCH ALL"],1,"SELECT is used to retrieve rows from a table."),
("SQL","Which clause filters rows before grouping?",["HAVING","ORDER BY","WHERE","GROUP BY"],2,"WHERE filters individual rows before grouping."),
("SQL","Which join returns matching rows from both tables?",["INNER JOIN","LEFT JOIN","CROSS JOIN","FULL JOIN"],0,"INNER JOIN returns rows with matching values in both tables."),
("SQL","Which function counts rows?",["SUM()","AVG()","COUNT()","TOTAL()"],2,"COUNT() returns the number of rows or non-null values."),
("SQL","Which clause sorts query results?",["GROUP BY","ORDER BY","SORT","ARRANGE"],1,"ORDER BY sorts the result set."),
("Excel","Which formula adds values in cells A1 to A5?",["=ADD(A1:A5)","=SUM(A1:A5)","=TOTAL(A1:A5)","=PLUS(A1:A5)"],1,"SUM adds the values in the selected range."),
("Excel","Which function tests a condition?",["COUNT","IF","LEFT","ROUND"],1,"IF returns one value when a condition is true and another when false."),
("Excel","Which feature summarizes data quickly?",["WordArt","PivotTable","Freeze Pane","Find"],1,"PivotTables summarize and analyze data."),
("Excel","What does $A$1 represent?",["Relative reference","Mixed reference","Absolute reference","Text"],2,"Dollar signs lock both the column and row."),
("Excel","Which function looks up a value vertically in a table?",["VLOOKUP","SUMIF","CONCAT","TODAY"],0,"VLOOKUP searches down the first column of a table."),
("Power BI","Which tool is used to clean and transform data?",["Power Query","PowerPoint","Notepad","OneDrive"],0,"Power Query is used for data transformation."),
("Power BI","What language is used for measures in Power BI?",["Python","DAX","HTML","Java"],1,"DAX stands for Data Analysis Expressions."),
("Power BI","Which visual is best for showing a trend over time?",["Pie chart","Line chart","Card","Table"],1,"Line charts are useful for showing trends over time."),
("Power BI","What connects tables in a data model?",["Themes","Relationships","Bookmarks","Shapes"],1,"Relationships connect tables using related columns."),
("Power BI","What is a slicer used for?",["Filtering report data","Writing code","Exporting files","Changing fonts"],0,"Slicers are interactive visual filters."),
("Java","Which keyword creates an object?",["class","new","this","void"],1,"The new keyword creates an object."),
("Java","Which concept allows one class to inherit another?",["Encapsulation","Inheritance","Abstraction","Overloading"],1,"Inheritance allows a class to reuse another class's features."),
("Java","Which method is the usual entry point of a Java program?",["start()","run()","main()","init()"],2,"The main method is the standard entry point."),
("Java","Which collection does not allow duplicate elements?",["List","Set","ArrayList","LinkedList"],1,"A Set stores unique elements."),
("Java","Which block handles an exception?",["try","catch","final","throw"],1,"The catch block handles exceptions thrown in a try block.")
]

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    os.makedirs(os.path.dirname(DB), exist_ok=True)
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT UNIQUE NOT NULL, password TEXT NOT NULL, created_at TEXT NOT NULL)""")
        con.execute("""CREATE TABLE IF NOT EXISTS attempts(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, topic TEXT NOT NULL, total INTEGER NOT NULL, correct INTEGER NOT NULL, score REAL NOT NULL, created_at TEXT NOT NULL, details TEXT, FOREIGN KEY(user_id) REFERENCES users(id))""")
        con.execute("""CREATE TABLE IF NOT EXISTS topic_progress(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, topic TEXT NOT NULL, completed INTEGER DEFAULT 0, updated_at TEXT, UNIQUE(user_id, topic))""")
        con.execute("""CREATE TABLE IF NOT EXISTS lesson_progress(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL, career_slug TEXT NOT NULL, lesson_index INTEGER NOT NULL, completed INTEGER DEFAULT 0, updated_at TEXT, UNIQUE(user_id, career_slug, lesson_index))""")
init_db()

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if "user_id" not in session:
            return redirect(url_for("login"))
        return fn(*args, **kwargs)
    return wrapper

def user_stats(uid):
    with db() as con:
        attempts = con.execute("SELECT COUNT(*) n, COALESCE(AVG(score),0) avg, COALESCE(SUM(correct),0) correct, COALESCE(SUM(total),0) total FROM attempts WHERE user_id=?", (uid,)).fetchone()
        recent = con.execute("SELECT * FROM attempts WHERE user_id=? ORDER BY id DESC LIMIT 5", (uid,)).fetchall()
    return attempts, recent

@app.route("/")
def index():
    if "user_id" in session:
        return redirect(url_for("dashboard"))
    return render_template("home.html")

@app.route("/register", methods=["GET","POST"])
def register():
    if request.method == "POST":
        name, email, password = request.form.get("name","").strip(), request.form.get("email","").strip().lower(), request.form.get("password","")
        if not name or not email or len(password) < 6:
            flash("Please enter all details. Password must be at least 6 characters.", "error")
        else:
            try:
                with db() as con:
                    cur = con.execute("INSERT INTO users(name,email,password,created_at) VALUES(?,?,?,?)",(name,email,generate_password_hash(password),datetime.now().isoformat(timespec="minutes")))
                    session["user_id"], session["name"] = cur.lastrowid, name
                return redirect(url_for("dashboard"))
            except sqlite3.IntegrityError:
                flash("An account with this email already exists.", "error")
    return render_template("auth.html", mode="register")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method == "POST":
        email, password = request.form.get("email","").strip().lower(), request.form.get("password","")
        with db() as con:
            user = con.execute("SELECT * FROM users WHERE email=?", (email,)).fetchone()
        if user and check_password_hash(user["password"], password):
            session["user_id"], session["name"] = user["id"], user["name"]
            return redirect(url_for("dashboard"))
        flash("Incorrect email or password.", "error")
    return render_template("auth.html", mode="login")

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

@app.route("/dashboard")
@login_required
def dashboard():
    stats, recent = user_stats(session["user_id"])
    with db() as con:
        completed = con.execute("SELECT COUNT(*) n FROM topic_progress WHERE user_id=? AND completed=1",(session["user_id"],)).fetchone()["n"]
    total_topics = sum(len(c["lessons"]) for c in CAREERS.values())
    with db() as con:
        lesson_done = con.execute("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND completed=1", (session["user_id"],)).fetchone()["n"]
    total_lessons = sum(len(c["lessons"]) for c in CAREERS.values())
    return render_template("dashboard.html", stats=stats, recent=recent, completed=lesson_done, total_topics=total_lessons, topics=TOPICS, careers=CAREERS)

@app.route("/practice", methods=["GET","POST"])
@login_required
def practice():
    if request.method == "POST":
        topic = request.form.get("topic","All")
        pool = [q for q in QUESTION_BANK if topic == "All" or q[0] == topic]
        if not pool:
            flash("No questions available for this topic yet.", "error")
            return redirect(url_for("practice"))
        count = min(10, len(pool))
        selected = random.sample(pool, count)
        session["quiz"] = [{"subject":q[0],"question":q[1],"options":q[2],"answer":q[3],"explanation":q[4]} for q in selected]
        return render_template("quiz.html", questions=session["quiz"], topic=topic)
    return render_template("practice_hub.html", careers=CAREERS, bank_count=sum(len(v) for v in ASSESSMENT_BANK.values()))

@app.route("/submit-quiz", methods=["POST"])
@login_required
def submit_quiz():
    quiz = session.pop("quiz", [])
    if not quiz:
        return redirect(url_for("practice"))
    answers, correct = [], 0
    for i, q in enumerate(quiz):
        val = request.form.get(f"q{i}", "")
        try: chosen = int(val)
        except: chosen = -1
        is_correct = chosen == q["answer"]
        correct += int(is_correct)
        answers.append({"question":q["question"],"chosen":chosen,"answer":q["answer"],"correct":is_correct,"explanation":q["explanation"],"options":q["options"]})
    score = round(correct / len(quiz) * 100, 1)
    topic = quiz[0]["subject"] if all(q["subject"] == quiz[0]["subject"] for q in quiz) else "Mixed"
    with db() as con:
        con.execute("INSERT INTO attempts(user_id,topic,total,correct,score,created_at,details) VALUES(?,?,?,?,?,?,?)",(session["user_id"],topic,len(quiz),correct,score,datetime.now().isoformat(timespec="minutes"),json.dumps(answers)))
    return render_template("result.html", correct=correct, total=len(quiz), score=score, answers=answers)

@app.route("/skills")
@login_required
def skills():
    return redirect(url_for("careers"))

@app.route("/topic-progress", methods=["POST"])
@login_required
def topic_progress():
    topic = request.form.get("topic")
    completed = 1 if request.form.get("completed") == "1" else 0
    with db() as con:
        con.execute("INSERT INTO topic_progress(user_id,topic,completed,updated_at) VALUES(?,?,?,?) ON CONFLICT(user_id,topic) DO UPDATE SET completed=excluded.completed,updated_at=excluded.updated_at",(session["user_id"],topic,completed,datetime.now().isoformat(timespec="minutes")))
    return redirect(url_for("skills"))

@app.route("/materials")
@login_required
def materials():
    return render_template("materials.html", materials=MATERIALS, careers=CAREERS)

@app.route("/reports")
@login_required
def reports():
    with db() as con:
        attempts = con.execute("SELECT * FROM attempts WHERE user_id=? ORDER BY id DESC",(session["user_id"],)).fetchall()
        by_topic = con.execute("SELECT topic, ROUND(AVG(score),1) avg_score, COUNT(*) attempts FROM attempts WHERE user_id=? GROUP BY topic ORDER BY avg_score DESC",(session["user_id"],)).fetchall()
    return render_template("reports.html", attempts=attempts, by_topic=by_topic)

@app.route("/tutor", methods=["GET","POST"])
@login_required
def tutor():
    answer = None
    prompt = ""
    if request.method == "POST":
        prompt = request.form.get("prompt","").strip()
        if prompt:
            answer = ask_ai(prompt)
    return render_template("tutor.html", answer=answer, prompt=prompt, ai_ready=bool(AI_API_KEY))

def ask_ai(prompt):
    if AI_API_KEY:
        try:
            import requests
            url = "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key=" + AI_API_KEY
            payload = {"contents":[{"parts":[{"text":"You are StudentPulse Study Tutor. Explain in simple student-friendly language with a short example. Question: "+prompt}]}]}
            r = requests.post(url, json=payload, timeout=25)
            r.raise_for_status()
            data = r.json()
            return data["candidates"][0]["content"]["parts"][0]["text"]
        except Exception:
            return "AI service abhi respond nahi kar pa rahi. API key/model access check karein, ya thodi der baad try karein."
    # Useful built-in fallback when no API key has been configured
    return ("**Study Tutor (demo mode)**\\n\\n"
            "Aapka question: " + prompt + "\\n\\n"
            "Is topic ko samajhne ke liye pehle definition padhein, phir ek chhota example banayein, "
            "aur last mein khud se 2 practice questions solve karein. Real AI answers enable karne ke liye "
            "project folder mein `.env` file banakar `GEMINI_API_KEY` add karein.")

@app.route("/careers")
@login_required
def careers():
    return render_template("careers.html", careers=CAREERS)

@app.route("/career/<slug>")
@login_required
def career_detail(slug):
    career = CAREERS.get(slug)
    if not career:
        flash("Career path not found.", "error")
        return redirect(url_for("careers"))
    with db() as con:
        history = con.execute("SELECT * FROM attempts WHERE user_id=? AND topic=? ORDER BY id DESC LIMIT 1", (session["user_id"], career["title"])).fetchone()
        completed = con.execute("SELECT COUNT(*) n FROM lesson_progress WHERE user_id=? AND career_slug=? AND completed=1", (session["user_id"], slug)).fetchone()["n"]
    return render_template("career_detail.html", career=career, slug=slug, latest=history, completed=completed)

@app.route("/assessment/<slug>", methods=["GET", "POST"])
@login_required
def career_assessment(slug):
    career = CAREERS.get(slug)
    if not career:
        return redirect(url_for("careers"))
    pool = ASSESSMENT_BANK.get(slug, [])
    if request.method == "POST":
        selected = session.pop("career_quiz", [])
        if not selected:
            flash("Assessment session expired. Please start again.", "error")
            return redirect(url_for("career_assessment", slug=slug))
        answers, correct, skill_stats = [], 0, {}
        for i, q in enumerate(selected):
            try: chosen = int(request.form.get(f"q{i}", "-1"))
            except ValueError: chosen = -1
            ok = chosen == q["answer"]
            correct += int(ok)
            stat = skill_stats.setdefault(q["skill"], {"correct":0,"total":0})
            stat["total"] += 1; stat["correct"] += int(ok)
            answers.append({"question":q["question"],"chosen":chosen,"answer":q["answer"],"correct":ok,"explanation":q["explanation"],"options":q["options"],"skill":q["skill"]})
        score = round(correct / len(selected) * 100, 1)
        detail = {"answers":answers,"skill_stats":skill_stats,"career_slug":slug}
        with db() as con:
            con.execute("INSERT INTO attempts(user_id,topic,total,correct,score,created_at,details) VALUES(?,?,?,?,?,?,?)", (session["user_id"],career["title"],len(selected),correct,score,datetime.now().isoformat(timespec="minutes"),json.dumps(detail)))
        level = "Strong foundation" if score >= 80 else ("Developing" if score >= 55 else "Beginner")
        gaps = [k for k,v in skill_stats.items() if v["correct"] / v["total"] < .6]
        return render_template("assessment_result.html", career=career, score=score, correct=correct, total=len(selected), skill_stats=skill_stats, gaps=gaps, level=level, slug=slug, answers=answers)
    if not pool:
        flash("Assessment questions are being prepared for this path.", "error")
        return redirect(url_for("career_detail", slug=slug))
    # Sample questions across every skill area so the report can show meaningful gaps.
    grouped = {}
    for item in pool:
        grouped.setdefault(item[0], []).append(item)
    selected = []
    for skill_questions in grouped.values():
        selected.extend(random.sample(skill_questions, min(2, len(skill_questions))))
    random.shuffle(selected)
    prepared = []
    for q in selected:
        options = list(q[2])
        correct_text = options[q[3]]
        random.shuffle(options)
        prepared.append({"skill":q[0],"question":q[1],"options":options,"answer":options.index(correct_text),"explanation":q[4]})
    session["career_quiz"] = prepared
    return render_template("career_assessment.html", career=career, questions=prepared, slug=slug)

@app.route("/learn/<slug>/<int:lesson_index>", methods=["GET", "POST"])
@login_required
def learn_lesson(slug, lesson_index):
    career = CAREERS.get(slug)
    if not career or lesson_index < 0 or lesson_index >= len(career["lessons"]):
        return redirect(url_for("careers"))
    lesson = career["lessons"][lesson_index]
    if request.method == "POST":
        with db() as con:
            con.execute("INSERT INTO lesson_progress(user_id,career_slug,lesson_index,completed,updated_at) VALUES(?,?,?,?,?) ON CONFLICT(user_id,career_slug,lesson_index) DO UPDATE SET completed=1,updated_at=excluded.updated_at", (session["user_id"],slug,lesson_index,1,datetime.now().isoformat(timespec="minutes")))
        flash("Lesson marked as completed. Keep going!", "success")
        next_index = min(lesson_index + 1, len(career["lessons"]) - 1)
        return redirect(url_for("learn_lesson", slug=slug, lesson_index=next_index))
    with db() as con:
        done = con.execute("SELECT completed FROM lesson_progress WHERE user_id=? AND career_slug=? AND lesson_index=?", (session["user_id"],slug,lesson_index)).fetchone()
    return render_template("lesson.html", career=career, slug=slug, lesson=lesson, lesson_index=lesson_index, done=bool(done and done["completed"]), total=len(career["lessons"]))

@app.route("/practice-career/<slug>", methods=["GET", "POST"])
@login_required
def career_practice(slug):
    career = CAREERS.get(slug)
    if not career: return redirect(url_for("careers"))
    if request.method == "POST":
        pool = ASSESSMENT_BANK.get(slug, [])
        selected = random.sample(pool, min(10, len(pool)))
        prepared = []
        for q in selected:
            options = list(q[2]); correct_text = options[q[3]]; random.shuffle(options)
            prepared.append({"subject":career["title"],"question":q[1],"options":options,"answer":options.index(correct_text),"explanation":q[4]})
        session["quiz"] = prepared
        return render_template("quiz.html", questions=session["quiz"], topic=career["title"])
    return render_template("career_practice.html", career=career, slug=slug, count=len(ASSESSMENT_BANK.get(slug, [])))


PROJECTS = {
    "data-analyst": [
        ("Retail Sales Analysis", "Analyse a sales CSV to find top products, monthly trends and regional performance.", ["Clean missing and duplicate values", "Calculate revenue and average order value", "Create 3 useful charts", "Write 5 business insights"], "Excel / SQL / Power BI"),
        ("Student Performance Dashboard", "Explore marks, attendance and subject-wise performance to identify patterns.", ["Design a clean data table", "Calculate pass percentage and averages", "Build filters by class and subject", "Summarise improvement areas"], "Excel / Power BI")],
    "python-developer": [("Expense Tracker", "Build a command-line expense tracker that stores and summarises expenses.", ["Add an expense with category and date", "List and filter saved expenses", "Calculate category totals", "Save data in a JSON or CSV file"], "Python / File handling"), ("Student Record Manager", "Create a small CRUD application for student records.", ["Add and validate student details", "Search and update records", "Delete a record safely", "Persist records in SQLite"], "Python / SQLite")],
    "java-developer": [("Library Management System", "Create a Java application to manage books and issue records.", ["Create Book and Member classes", "Add and search books", "Issue and return books", "Handle invalid operations with exceptions"], "Java / OOP"), ("Bank Account Simulator", "Model basic banking operations using object-oriented programming.", ["Create an Account class", "Implement deposit and withdrawal", "Validate insufficient balance", "Store multiple accounts in a collection"], "Java / Collections")],
    "web-developer": [("Personal Portfolio", "Build a responsive portfolio that presents skills and projects.", ["Create semantic HTML sections", "Style with responsive CSS", "Add JavaScript form validation", "Test on mobile and desktop"], "HTML / CSS / JavaScript"), ("Task Manager", "Build a small task app with add, complete and delete actions.", ["Create task input and list", "Add complete and delete actions", "Save tasks in local storage", "Make the layout responsive"], "JavaScript / DOM")],
    "sql-developer": [("Retail Database Design", "Design a relational database for customers, orders and products.", ["Create related tables and primary keys", "Insert sample records", "Write joins and aggregate queries", "Use a subquery or CTE for a business question"], "SQL / Database design"), ("Library Query Challenge", "Answer library management questions using SQL queries.", ["Create Books, Members and Loans tables", "Find overdue loans", "Find most borrowed books", "Use GROUP BY and joins"], "SQL / Joins / Aggregation")],
    "power-bi-developer": [("Sales Performance Dashboard", "Build a dashboard that helps a manager understand sales performance.", ["Import and clean a sales dataset", "Create a date table and relationships", "Write revenue and growth measures", "Build KPI cards, trend and category visuals"], "Power BI / DAX"), ("HR Analytics Dashboard", "Analyse headcount, attrition and department-level patterns.", ["Clean employee data", "Create attrition measures", "Compare departments and tenure", "Write a short findings summary"], "Power Query / DAX")],
    "software-tester": [("Test a Login Feature", "Prepare and execute test cases for a sample login page.", ["Write positive and negative test cases", "Check empty and invalid inputs", "Record expected and actual results", "Write reproducible bug reports"], "Manual testing / Bug reporting"), ("API Test Plan", "Create a test plan for a simple user API.", ["List GET, POST, PUT and DELETE scenarios", "Check status codes and response fields", "Test invalid and missing data", "Summarise defects"], "API testing / Postman")],
    "digital-marketing": [("SEO Content Plan", "Create a search-focused content plan for a small business.", ["Define target audience and intent", "Research 10 relevant keywords", "Create page titles and outlines", "Choose metrics to track results"], "SEO / Content strategy"), ("Social Campaign Analysis", "Plan and evaluate a small social media campaign.", ["Set a measurable campaign objective", "Choose audience and content formats", "Create a 1-week content calendar", "Calculate engagement rate and CTR"], "Social media / Analytics")]
}

INTERVIEW_QUESTIONS = {
    "data-analyst": [("What is the difference between data and information?", "Data is raw facts; information is data processed into a useful context."), ("When would you use a LEFT JOIN?", "When you need every row from the left table and matching rows from the right table; unmatched right-side values appear as NULL."), ("What is a PivotTable used for?", "It quickly groups and summarises data, such as sales by region or month."), ("What is the purpose of data cleaning?", "To handle missing, duplicate, inconsistent or invalid values before analysis."), ("How would you explain an insight to a non-technical manager?", "State the finding, support it with a clear metric or visual, explain its business impact and suggest an action.")],
    "python-developer": [("What is the difference between a list and a tuple?", "A list is mutable; a tuple is immutable."), ("What is a dictionary?", "A collection that stores key-value pairs and supports lookup by key."), ("Why do we use functions?", "Functions organise reusable logic, reduce repetition and make code easier to test."), ("What is exception handling?", "Handling runtime errors with constructs such as try and except so the program can respond safely."), ("What is OOP?", "A programming approach that organises code around objects containing data and behaviour.")],
    "java-developer": [("What is the JVM?", "The Java Virtual Machine runs Java bytecode and provides a runtime environment."), ("What is a constructor?", "A special class member used to initialise an object when it is created."), ("Overloading vs overriding?", "Overloading uses the same method name with different parameters; overriding changes inherited method behaviour."), ("What is encapsulation?", "Bundling data and methods together and controlling access to internal state."), ("What is an interface?", "A contract that specifies methods a class agrees to implement.")],
    "web-developer": [("What is semantic HTML?", "Using elements that describe the meaning and structure of content, such as main, nav and article."), ("What is the DOM?", "A tree representation of a web document that JavaScript can read and modify."), ("What is responsive design?", "Designing layouts that adapt to different screen sizes and devices."), ("GET vs POST?", "GET retrieves a resource; POST usually submits data to create or process a resource."), ("What is an API?", "A defined interface that allows software systems to communicate.")],
    "sql-developer": [("Primary key vs foreign key?", "A primary key uniquely identifies a row; a foreign key references a key in another table."), ("WHERE vs HAVING?", "WHERE filters rows before grouping; HAVING filters groups after aggregation."), ("What is normalization?", "Organising tables to reduce unnecessary duplication and update anomalies."), ("What is an index?", "A data structure that can speed up retrieval, with storage and write-performance trade-offs."), ("What is a transaction?", "A logical unit of work that should satisfy ACID properties.")],
    "power-bi-developer": [("What is Power Query?", "The data connection and transformation tool used to import and shape data."), ("Measure vs calculated column?", "A measure is evaluated in filter context; a calculated column is computed row by row and stored in the model."), ("What is a relationship?", "A model connection between tables using related columns."), ("What is DAX?", "Data Analysis Expressions, used for calculations in Power BI models."), ("Why use a date table?", "It supports consistent time-based analysis and time intelligence calculations.")],
    "software-tester": [("What is the difference between verification and validation?", "Verification checks whether work products meet specifications; validation checks whether the product meets user needs."), ("What is a test case?", "A documented set of preconditions, inputs, steps and expected results."), ("Severity vs priority?", "Severity describes impact; priority describes urgency of fixing the defect."), ("What is regression testing?", "Retesting after a change to check that existing functionality still works."), ("What makes a good bug report?", "A clear title, environment, reproducible steps, expected and actual results, and evidence.")],
    "digital-marketing": [("What is SEO?", "Search engine optimisation improves a website's visibility in unpaid search results."), ("What is conversion rate?", "The percentage of users who complete a desired action."), ("What is CTR?", "Click-through rate: clicks divided by impressions, multiplied by 100."), ("What is A/B testing?", "Comparing two variants under similar conditions to learn which performs better."), ("What is a target audience?", "The defined group of people a campaign or product is intended to reach.")]
}

@app.route("/projects")
@login_required
def projects():
    return render_template("projects.html", careers=CAREERS, projects=PROJECTS)

@app.route("/interview")
@login_required
def interview():
    return render_template("interview.html", careers=CAREERS, questions=INTERVIEW_QUESTIONS)

@app.route("/resume", methods=["GET", "POST"])
@login_required
def resume_builder():
    details = None
    if request.method == "POST":
        details = {key: request.form.get(key, "").strip() for key in ["full_name", "email", "phone", "location", "summary", "skills", "education", "projects"]}
        if not details["full_name"]:
            flash("Please enter your name to create the resume preview.", "error")
            details = None
    return render_template("resume.html", details=details)

@app.route("/health")
def health():
    return jsonify({"status":"ok","app":"StudentPulse"})
if __name__ == "__main__":
    app.run(debug=True)
