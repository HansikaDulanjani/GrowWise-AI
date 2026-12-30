
import sqlite3
import bcrypt
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DB_PATH = BASE_DIR / "database" / "growwise.db"

DEMO_PASSWORD = "GrowWise@123"


def seed_database():
    connection = sqlite3.connect(DB_PATH)
    connection.execute("PRAGMA foreign_keys = ON")
    cursor = connection.cursor()

    # 1. DEPARTMENTS
    
    departments = [
        "Data & Analytics",
        "Information Technology",
        "Human Resources",
        "Marketing",
        "Operations"
    ]

    for department in departments:
        cursor.execute(
            "INSERT OR IGNORE INTO departments (department_name) VALUES (?)",
            (department,)
        )

    def department_id(name):
        cursor.execute(
            "SELECT department_id FROM departments WHERE department_name=?",
            (name,)
        )
        return cursor.fetchone()[0]

    # 2. JOB ROLES

    roles = {
        "Data Analyst": "Data & Analytics",
        "Data Scientist": "Data & Analytics",
        "Software Engineer": "Information Technology",
        "UI/UX Designer": "Information Technology",
        "HR Specialist": "Human Resources",
        "Marketing Executive": "Marketing",
        "Project Manager": "Operations",
        "HR Manager": "Human Resources"
    }

    for role, department in roles.items():
        cursor.execute(
            """INSERT OR IGNORE INTO job_roles
               (role_name, department_id) VALUES (?, ?)""",
            (role, department_id(department))
        )

    def role_id(name):
        cursor.execute(
            "SELECT role_id FROM job_roles WHERE role_name=?",
            (name,)
        )
        return cursor.fetchone()[0]

    # 3. SKILLS
   
    skills = {
        "Python": "Technical",
        "SQL": "Technical",
        "Power BI": "Technical",
        "Machine Learning": "Technical",
        "Data Analysis": "Technical",
        "Java": "Technical",
        "HTML & CSS": "Technical",
        "UI/UX Design": "Technical",
        "Communication": "Soft Skill",
        "Teamwork": "Soft Skill",
        "Problem Solving": "Soft Skill",
        "Leadership": "Soft Skill",
        "Project Management": "Professional",
        "Time Management": "Professional",
        "Digital Marketing": "Technical"
    }

    for skill, category in skills.items():
        cursor.execute(
            """INSERT OR IGNORE INTO skills
               (skill_name, skill_category) VALUES (?, ?)""",
            (skill, category)
        )

    def skill_id(name):
        cursor.execute(
            "SELECT skill_id FROM skills WHERE skill_name=?",
            (name,)
        )
        return cursor.fetchone()[0]

    # 4. REQUIRED SKILLS FOR JOB ROLES

    required_skills = {
        "Data Analyst": {
            "Python": 4, "SQL": 5, "Power BI": 4,
            "Data Analysis": 5, "Communication": 4,
            "Problem Solving": 4
        },
        "Data Scientist": {
            "Python": 5, "SQL": 4, "Machine Learning": 5,
            "Data Analysis": 5, "Problem Solving": 5
        },
        "Software Engineer": {
            "Python": 3, "Java": 5, "SQL": 3,
            "HTML & CSS": 4, "Problem Solving": 5,
            "Teamwork": 4
        },
        "UI/UX Designer": {
            "UI/UX Design": 5, "HTML & CSS": 3,
            "Communication": 4, "Problem Solving": 4
        },
        "HR Specialist": {
            "Communication": 5, "Teamwork": 4,
            "Time Management": 4, "Leadership": 3
        },
        "Marketing Executive": {
            "Digital Marketing": 5, "Communication": 5,
            "Data Analysis": 3, "Teamwork": 4
        },
        "Project Manager": {
            "Project Management": 5, "Leadership": 5,
            "Communication": 5, "Time Management": 5
        },
        "HR Manager": {
            "Communication": 5, "Leadership": 5,
            "Teamwork": 5, "Time Management": 4
        }
    }

    for role, requirements in required_skills.items():
        for skill, level in requirements.items():
            cursor.execute(
                """INSERT OR IGNORE INTO role_required_skills
                   (role_id, skill_id, required_level)
                   VALUES (?, ?, ?)""",
                (role_id(role), skill_id(skill), level)
            )

    # 5. USERS
   
    employees = [
        ("Emily Johnson", "emily@growwise.demo",
         "Data & Analytics", "Data Analyst"),
        ("Daniel Smith", "daniel@growwise.demo",
         "Information Technology", "Software Engineer"),
        ("Sophia Williams", "sophia@growwise.demo",
         "Information Technology", "UI/UX Designer"),
        ("James Brown", "james@growwise.demo",
         "Human Resources", "HR Specialist"),
        ("Olivia Davis", "olivia@growwise.demo",
         "Marketing", "Marketing Executive"),
        ("Noah Wilson", "noah@growwise.demo",
         "Operations", "Project Manager")
    ]

    password_hash = bcrypt.hashpw(
        DEMO_PASSWORD.encode("utf-8"),
        bcrypt.gensalt()
    ).decode("utf-8")

    users = [
        ("GrowWise Administrator", "admin@growwise.demo",
         "hr", "Human Resources", "HR Manager")
    ]

    for name, email, dept, role in employees:
        users.append((name, email, "employee", dept, role))

    for name, email, user_role, dept, role in users:
        cursor.execute(
            """INSERT OR IGNORE INTO users
               (full_name, email, password_hash, user_role,
                department_id, role_id)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (name, email, password_hash, user_role,
             department_id(dept), role_id(role))
        )

    def user_id(email):
        cursor.execute(
            "SELECT user_id FROM users WHERE email=?",
            (email,)
        )
        return cursor.fetchone()[0]

    # 6. EMPLOYEE SKILLS

    employee_skill_data = {
        "emily@growwise.demo": {
            "Python": 3, "SQL": 4, "Power BI": 2,
            "Data Analysis": 3, "Communication": 3,
            "Problem Solving": 4
        },
        "daniel@growwise.demo": {
            "Python": 4, "Java": 3, "SQL": 3,
            "HTML & CSS": 4, "Problem Solving": 4,
            "Teamwork": 3
        },
        "sophia@growwise.demo": {
            "UI/UX Design": 4, "HTML & CSS": 2,
            "Communication": 3, "Problem Solving": 4
        },
        "james@growwise.demo": {
            "Communication": 3, "Teamwork": 4,
            "Time Management": 3, "Leadership": 2
        },
        "olivia@growwise.demo": {
            "Digital Marketing": 3, "Communication": 4,
            "Data Analysis": 2, "Teamwork": 3
        },
        "noah@growwise.demo": {
            "Project Management": 3, "Leadership": 3,
            "Communication": 4, "Time Management": 2
        }
    }

    for email, employee_skills in employee_skill_data.items():
        for skill, level in employee_skills.items():
            cursor.execute(
                """INSERT OR IGNORE INTO employee_skills
                   (user_id, skill_id, proficiency_level)
                   VALUES (?, ?, ?)""",
                (user_id(email), skill_id(skill), level)
            )

    # 7. COURSES

    courses = [
        ("Python for Data Analysis",
         "Learn Python programming and data manipulation.",
         "Python", "Intermediate", 8,
         "https://www.kaggle.com/learn/python"),

        ("SQL Fundamentals",
         "Learn database queries and data retrieval.",
         "SQL", "Beginner", 6,
         "https://www.w3schools.com/sql/"),

        ("Power BI Essentials",
         "Create interactive dashboards and reports.",
         "Power BI", "Intermediate", 10,
         "https://learn.microsoft.com/en-us/training/powerplatform/power-bi/"),

        ("Machine Learning Foundations",
         "Understand machine learning concepts and models.",
         "Machine Learning", "Advanced", 12,
         "https://scikit-learn.org/stable/tutorial/index.html"),

        ("Data Analysis Fundamentals",
         "Develop analytical and data interpretation skills.",
         "Data Analysis", "Beginner", 7,
         "https://www.kaggle.com/learn/data-visualization"),

        ("Java Programming",
         "Develop object-oriented programming skills.",
         "Java", "Intermediate", 10,
         "https://dev.java/learn/"),

        ("HTML and CSS Essentials",
         "Learn the foundations of web development.",
         "HTML & CSS", "Beginner", 6,
         "https://www.w3schools.com/"),

        ("UI/UX Design Principles",
         "Learn user experience and interface design.",
         "UI/UX Design", "Intermediate", 8,
         "https://www.figma.com/resource-library/"),

        ("Effective Communication",
         "Improve workplace communication skills.",
         "Communication", "Beginner", 4,
         "https://www.coursera.org/"),

        ("Team Collaboration",
         "Build effective teamwork and collaboration skills.",
         "Teamwork", "Beginner", 3,
         "https://www.coursera.org/"),

        ("Leadership Essentials",
         "Develop leadership and team management skills.",
         "Leadership", "Intermediate", 6,
         "https://www.coursera.org/"),

        ("Project Management Basics",
         "Understand project planning and management.",
         "Project Management", "Beginner", 8,
         "https://www.pmi.org/learning"),

        ("Digital Marketing Fundamentals",
         "Learn modern digital marketing strategies.",
         "Digital Marketing", "Beginner", 7,
         "https://skillshop.withgoogle.com/"),

        ("Time Management at Work",
         "Improve productivity and time management.",
         "Time Management", "Beginner", 3,
         "https://www.coursera.org/")
    ]

    course_ids = {}

    for title, description, skill, difficulty, hours, url in courses:
        cursor.execute(
            "SELECT course_id FROM courses WHERE course_title=?",
            (title,)
        )
        result = cursor.fetchone()

        if result:
            course_id = result[0]
        else:
            cursor.execute(
                """INSERT INTO courses
                   (course_title, description, skill_id,
                    difficulty_level, duration_hours, resource_url)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (title, description, skill_id(skill),
                 difficulty, hours, url)
            )
            course_id = cursor.lastrowid

        course_ids[title] = course_id

    # 8. SAMPLE ENROLLMENTS

    enrollment_data = [
        ("emily@growwise.demo", "Python for Data Analysis", 65),
        ("emily@growwise.demo", "Power BI Essentials", 30),
        ("daniel@growwise.demo", "Java Programming", 80),
        ("daniel@growwise.demo", "SQL Fundamentals", 100),
        ("sophia@growwise.demo", "UI/UX Design Principles", 55),
        ("james@growwise.demo", "Effective Communication", 40),
        ("olivia@growwise.demo", "Digital Marketing Fundamentals", 75),
        ("noah@growwise.demo", "Project Management Basics", 20)
    ]

    for email, title, progress in enrollment_data:
        uid = user_id(email)
        cid = course_ids[title]

        cursor.execute(
            """SELECT enrollment_id FROM enrollments
               WHERE user_id=? AND course_id=?""",
            (uid, cid)
        )

        if not cursor.fetchone():
            status = "Completed" if progress == 100 else "In Progress"

            cursor.execute(
                """INSERT INTO enrollments
                   (user_id, course_id, progress, status, completed_at)
                   VALUES (?, ?, ?, ?, ?)""",
                (uid, cid, progress, status,
                 "2026-12-20" if progress == 100 else None)
            )

    # 9. LEARNING PROGRAMS

    programs = [
        ("Data Analytics Development",
         "Build analytical and business intelligence capabilities."),
        ("Professional Communication",
         "Improve communication and collaboration skills."),
        ("Future Leaders Program",
         "Develop leadership and management capabilities.")
    ]

    for program_name, description in programs:
        cursor.execute(
            """SELECT program_id FROM learning_programs
               WHERE program_name=?""",
            (program_name,)
        )

        if cursor.fetchone() is None:
            cursor.execute(
                """INSERT INTO learning_programs
                   (program_name, description, created_by)
                   VALUES (?, ?, ?)""",
                (program_name, description,
                 user_id("admin@growwise.demo"))
            )

    # 10. ASSESSMENTS AND RESULTS

    assessment_data = [
        ("Python Knowledge Assessment", "Python"),
        ("SQL Knowledge Assessment", "SQL"),
        ("Communication Skills Assessment", "Communication"),
        ("Leadership Skills Assessment", "Leadership")
    ]

    assessment_ids = {}

    for title, skill in assessment_data:
        cursor.execute(
            "SELECT assessment_id FROM assessments WHERE assessment_name=?",
            (title,)
        )
        result = cursor.fetchone()

        if result:
            aid = result[0]
        else:
            cursor.execute(
                """INSERT INTO assessments
                   (assessment_name, skill_id, description)
                   VALUES (?, ?, ?)""",
                (title, skill_id(skill),
                 f"Assessment of {skill} proficiency.")
            )
            aid = cursor.lastrowid

        assessment_ids[title] = aid

    results = [
        ("emily@growwise.demo", "Python Knowledge Assessment", 72),
        ("emily@growwise.demo", "SQL Knowledge Assessment", 85),
        ("daniel@growwise.demo", "Python Knowledge Assessment", 88),
        ("james@growwise.demo", "Communication Skills Assessment", 68),
        ("noah@growwise.demo", "Leadership Skills Assessment", 75)
    ]

    for email, title, score in results:
        uid = user_id(email)
        aid = assessment_ids[title]

        cursor.execute(
            """SELECT result_id FROM assessment_results
               WHERE user_id=? AND assessment_id=?""",
            (uid, aid)
        )

        if not cursor.fetchone():
            cursor.execute(
                """INSERT INTO assessment_results
                   (user_id, assessment_id, score)
                   VALUES (?, ?, ?)""",
                (uid, aid, score)
            )

    connection.commit()
    connection.close()

    print("GrowWise AI demo data seeded successfully!")
    print("1 HR account and 6 employee accounts created.")
    print("Departments, skills, courses and learning records added.")


if __name__ == "__main__":
    seed_database()
