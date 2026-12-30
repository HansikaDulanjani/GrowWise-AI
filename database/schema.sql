PRAGMA foreign_keys = ON;

-- 1. Departments
CREATE TABLE IF NOT EXISTS departments (
    department_id INTEGER PRIMARY KEY AUTOINCREMENT,
    department_name TEXT NOT NULL UNIQUE
);

-- 2. Job Roles
CREATE TABLE IF NOT EXISTS job_roles (
    role_id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_name TEXT NOT NULL UNIQUE,
    department_id INTEGER,
    FOREIGN KEY (department_id)
        REFERENCES departments(department_id)
);

-- 3. Users
CREATE TABLE IF NOT EXISTS users (
    user_id INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name TEXT NOT NULL,
    email TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    user_role TEXT NOT NULL
        CHECK (user_role IN ('employee', 'hr')),
    department_id INTEGER,
    role_id INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (department_id)
        REFERENCES departments(department_id),
    FOREIGN KEY (role_id)
        REFERENCES job_roles(role_id)
);

-- 4. Skills
CREATE TABLE IF NOT EXISTS skills (
    skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    skill_name TEXT NOT NULL UNIQUE,
    skill_category TEXT NOT NULL
);

-- 5. Employee Skills
CREATE TABLE IF NOT EXISTS employee_skills (
    employee_skill_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    proficiency_level INTEGER NOT NULL
        CHECK (proficiency_level BETWEEN 1 AND 5),
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id),
    UNIQUE(user_id, skill_id)
);

-- 6. Required Skills for Job Roles
CREATE TABLE IF NOT EXISTS role_required_skills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    role_id INTEGER NOT NULL,
    skill_id INTEGER NOT NULL,
    required_level INTEGER NOT NULL
        CHECK (required_level BETWEEN 1 AND 5),
    FOREIGN KEY (role_id) REFERENCES job_roles(role_id),
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id),
    UNIQUE(role_id, skill_id)
);

-- 7. Courses
CREATE TABLE IF NOT EXISTS courses (
    course_id INTEGER PRIMARY KEY AUTOINCREMENT,
    course_title TEXT NOT NULL,
    description TEXT,
    skill_id INTEGER,
    difficulty_level TEXT,
    duration_hours REAL DEFAULT 0,
    resource_url TEXT,
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

-- 8. Employee Enrolments
CREATE TABLE IF NOT EXISTS enrollments (
    enrollment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    progress INTEGER DEFAULT 0
        CHECK (progress BETWEEN 0 AND 100),
    status TEXT DEFAULT 'Enrolled',
    enrolled_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    completed_at TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (course_id) REFERENCES courses(course_id)
);

-- 9. Learning Programs
CREATE TABLE IF NOT EXISTS learning_programs (
    program_id INTEGER PRIMARY KEY AUTOINCREMENT,
    program_name TEXT NOT NULL,
    description TEXT,
    created_by INTEGER,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (created_by) REFERENCES users(user_id)
);

-- 10. Program Courses
CREATE TABLE IF NOT EXISTS program_courses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    program_id INTEGER NOT NULL,
    course_id INTEGER NOT NULL,
    FOREIGN KEY (program_id)
        REFERENCES learning_programs(program_id),
    FOREIGN KEY (course_id)
        REFERENCES courses(course_id)
);

-- 11. Assessments
CREATE TABLE IF NOT EXISTS assessments (
    assessment_id INTEGER PRIMARY KEY AUTOINCREMENT,
    assessment_name TEXT NOT NULL,
    skill_id INTEGER,
    description TEXT,
    FOREIGN KEY (skill_id) REFERENCES skills(skill_id)
);

-- 12. Assessment Results
CREATE TABLE IF NOT EXISTS assessment_results (
    result_id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    assessment_id INTEGER NOT NULL,
    score REAL NOT NULL,
    assessment_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (user_id) REFERENCES users(user_id),
    FOREIGN KEY (assessment_id)
        REFERENCES assessments(assessment_id)
);