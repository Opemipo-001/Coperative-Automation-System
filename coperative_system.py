import pymysql as pms
import hashlib
import datetime
from decimal import Decimal

dob="24-09-2003"
formatted_dob=datetime.datetime.strptime(dob, '%d-%m-%Y').strftime("%Y-%m-%d")

# import hashlib
# print(hashlib.sha256("Lawal1990".encode()).hexdigest())


mycon=pms.connect(host="127.0.0.1", user="root", passwd='@Feyikemi2006')
# print(" DB CONNECTION DONE")
mycursor=mycon.cursor()
# print(mycursor)
# mycursor.execute("CREATE DATABASE coperativesystem_db")
mycon.select_db('coperativesystem_db')
# print("SUCCESSFUL")
mycursor = mycon.cursor()

# USERS TABLE
# mycursor.execute("""
# CREATE TABLE IF NOT EXISTS users (
#     id INT PRIMARY KEY AUTO_INCREMENT,
#     username VARCHAR(50) UNIQUE NOT NULL,
#     fname VARCHAR(30),
#     lname VARCHAR(30),
#     address VARCHAR(70),
#     mobile_no VARCHAR(15),
#     dob DATE,
#     gurantor VARCHAR(50),
#     guarantor_phone_no VARCHAR(15),
#     password VARCHAR(64),
#     balance DECIMAL(10,2) DEFAULT 0,
#     user_type ENUM('admin', 'member') DEFAULT 'member'
# )
# """)
# print("✅ users table created.")

# # LOANS TABLE
# mycursor.execute("""
# CREATE TABLE IF NOT EXISTS loans (
#     loan_id INT PRIMARY KEY AUTO_INCREMENT,
#     user_id INT NOT NULL,
#     amount DECIMAL(10,2) NOT NULL,
#     status ENUM("PENDING", "APPROVED", "REJECTED", "PAID") DEFAULT "PENDING",
#     date_borrowed DATE DEFAULT (CURRENT_DATE),
#     due_date DATE GENERATED ALWAYS AS (DATE_ADD(date_borrowed, INTERVAL 6 MONTH)) STORED,
#     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
# )
# """)
# print("✅ loans table created.")

# # FEEDBACK TABLE
# mycursor.execute("""
# CREATE TABLE IF NOT EXISTS feedback (
#     id INT PRIMARY KEY AUTO_INCREMENT,
#     user_id INT NOT NULL,
#     message TEXT NOT NULL,
#     date DATETIME DEFAULT CURRENT_TIMESTAMP,
#     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
# )
# """)
# print("✅ feedback table created.")

# # TRANSACTIONS TABLE
# mycursor.execute("""
# CREATE TABLE IF NOT EXISTS transactions (
#     id INT PRIMARY KEY AUTO_INCREMENT,
#     user_id INT NOT NULL,
#     type ENUM('SAVING', 'REPAYMENT') NOT NULL,
#     amount DECIMAL(10,2) NOT NULL,
#     date DATETIME DEFAULT CURRENT_TIMESTAMP,
#     FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
# )
# """)
# print("✅ transactions table created.")

# mycon.commit()
# print("✅ All tables created successfully.")

# USER CLASS (This initializes a user with username and hashed password)
class User:
    def __init__(self, username, password):
        self.username = username
        self.password = self.hash_password(password)

    def hash_password(self, password):
        return hashlib.sha256(password.encode()).hexdigest()

    def signup(self, fname, lname, address, mobile_no, dob, guarantor, guarantor_phone, user_type='member'):
        try:
            mycursor.execute("""
                INSERT INTO users (username, fname, lname, address, mobile_no, dob, gurantor, guarantor_phone_no, password, balance, user_type)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, 1000, %s)
            """, (self.username, fname, lname, address, mobile_no, dob, guarantor, guarantor_phone, self.password, user_type))
            mycon.commit()
            print(f"✅ Signup successful. Welcome {self.username} 🎉. Your starting balance is ₦1000.")
            print("You can now login to your account.\n")
        except pms.MySQLError as err:
            print("Error:", err)

    def login(self):
        mycursor.execute("SELECT * FROM users WHERE username=%s AND password=%s", (self.username, self.password))
        result = mycursor.fetchone()
        if result:
            print("✅ Login successful.")
            return result 
        else:
            print("❌ Login failed. Incorrect username or password.")
            return False

# # MEMBER CLASS 
class Member(User):
    def __init__(self, username, password):
        super().__init__(username, password)
        self.user = self.login()
        if self.user:
            self.user_id = self.user[0]
        else:
            print("Login failed.")
            self.user_id = None

    def save_money(self, amount):
        mycursor.execute("UPDATE users SET balance = balance + %s WHERE id = %s", (amount, self.user_id))
        mycursor.execute("INSERT INTO transactions (user_id, type, amount) VALUES (%s, 'SAVING', %s)", (self.user_id, amount))
        mycon.commit()
        print(f"Saved ₦{amount} successfully.")
        
    def apply_loan(self, amount):
        mycursor.execute("""INSERT INTO loans (user_id, amount, status, date_borrowed)
                         VALUES (%s, %s, %s, %s)""", (self.user_id, amount, 'PENDING', datetime.datetime.now()))
        print("✅ Loan application submitted successfully.")

    def repay_loan(self, amount):  # Get the earliest unpaid approved loan
        mycursor.execute("""
        SELECT loan_id, amount, intrest
        FROM loans 
        WHERE user_id = %s AND status = 'APPROVED' 
        ORDER BY date_borrowed ASC
        LIMIT 1
        """, (self.user_id,))

        loan = mycursor.fetchone()

        if not loan:
            print("No approved loan to repay.")
            return

        loan_id, loan_amount, interest = loan
        total_due = loan_amount + interest
        
        # Convert all to Decimal
        amount = Decimal(str(amount))
        loan_amount = Decimal(str(loan_amount))
        interest = Decimal(str(interest))


        if amount >   total_due:
            print("❌ You cannot pay more than the loan amount.")
            return

        new_balance = total_due - amount

        if new_balance == 0:
            mycursor.execute("UPDATE loans SET status='PAID' WHERE loan_id=%s", (loan_id,))
            print("✅ Loan fully repaid!")
        else:
            print(f"✅ Payment successful. Balance remaining: ₦{new_balance:.2f}")

        mycursor.execute("INSERT INTO transactions (user_id, type, amount) VALUES (%s, 'REPAYMENT', %s)", (self.user_id, amount))
        mycon.commit()
    
    def drop_feedback(self, message):
        mycursor.execute("INSERT INTO feedback (user_id, message) VALUES (%s, %s)", (self.user_id, message))
        mycon.commit()
        print("✅ Feedback submitted successfully. Thank you!")

    def view_transactions(self):
        mycursor.execute("SELECT type, amount, date FROM transactions WHERE user_id=%s", (self.user_id,))
        transactions = mycursor.fetchall()
        print("\n--- Transaction History ---")
        for t in transactions:
            print(f"{t[2]} | {t[0]} | ₦{t[1]}")

    def view_loan_history(self):
        mycursor.execute("""
            SELECT amount, intrest, date_borrowed, due_date, status 
            FROM loans 
            WHERE user_id = %s
        """, (self.user_id,))
        loans = mycursor.fetchall()

        if not loans:
            print("📭 No loan history yet.")
            return

        print("\n📄 Loan History:")
        for loan in loans:
            amount, interest, date_borrowed, due_date, status = loan
            mycursor.execute("""
                SELECT SUM(amount) FROM transactions 
                WHERE user_id=%s AND type='REPAYMENT'
            """, (self.user_id,))
            paid = mycursor.fetchone()[0] or 0
            balance = (amount + interest) - paid
            print(f"Amount: ₦{amount} | Interest: ₦{interest} | Borrowed: {date_borrowed.strftime('%Y-%m-%d')} | Due: {due_date.strftime('%Y-%m-%d')} | Paid: ₦{paid} | Balance: ₦{balance} | Status: {status}")
            

    def view_loan_status(self):
        mycursor.execute("""
        SELECT loan_id, amount, intrest, status, date_borrowed 
        FROM loans 
        WHERE user_id = %s 
        ORDER BY date_borrowed DESC
        LIMIT 1
        """, (self.user_id,))
        loan = mycursor.fetchone()

        if not loan:
            print("📭 You have no loan applications yet.")
            return
        loan_id, amount, interest, status, date_borrowed = loan


            # Get total repayment
        mycursor.execute("""
                         SELECT SUM(amount) FROM transactions 
                WHERE user_id = %s AND type = 'REPAYMENT'
            """, (self.user_id,))
        repaid = mycursor.fetchone()[0] or 0

        total_due = amount + interest
        balance = total_due - repaid

        print(f"""
Loan Status Report:
Amount Borrowed: ₦{amount}
Interest: ₦{interest}
Total Due: ₦{total_due}
Date Borrowed: {date_borrowed.strftime('%Y-%m-%d')}
Status: {status}
Repaid So Far: ₦{repaid}
Balance Remaining: ₦{balance}
""")

# ADMIN CLASS 
class Admin(User):
    def __init__(self, username, password):
        super().__init__(username, password)

    def view_pending_loans(self):
        mycursor.execute("""
            SELECT l.loan_id, u.id, u.username, l.amount, l.date_borrowed
            FROM loans l
            JOIN users u ON l.user_id = u.id
            WHERE l.status = 'PENDING'
        """)
        pending = mycursor.fetchall()

        if not pending:
            print("📭 No pending loan requests.")
        else:
            print("\n📌 Pending Loan Requests:")
            for loan_id, user_id, username, amount, date_borrowed in pending:
                print(f"Loan ID: {loan_id} | User ID: {user_id} | Username: {username} | Amount: ₦{amount} | Date: {date_borrowed}")

    def list_members(self):
        mycursor.execute("SELECT id, username, fname, lname FROM users WHERE user_type='member'")
        members = mycursor.fetchall()

        print("\n👥 List of Members:")
        for m in members:
            print(f"ID: {m[0]} | Username: {m[1]} | Name: {m[2]} {m[3]}")
            
    def view_member_profile(self, member_id):
        mycursor.execute("""
        SELECT username, fname, lname, address, mobile_no, dob, gurantor, guarantor_phone_no
        FROM users WHERE id=%s
    """, (member_id,))
        user = mycursor.fetchone()

        if user:
            print("\n👤 Member Profile:")
            print(f"Username: {user[0]}")
            print(f"Full Name: {user[1]} {user[2]}")
            print(f"Address: {user[3]}")
            print(f"Mobile: {user[4]}")
            print(f"DOB: {user[5]}")
            print(f"Guarantor: {user[6]}")
            print(f"Guarantor Phone: {user[7]}")
        else:
            print("❌ Member not found.")

    def view_all_loans(self):
        mycursor.execute("""
            SELECT u.username, l.amount, l.status, l.date_borrowed, l.due_date
            FROM loans l
            JOIN users u ON l.user_id = u.id
            ORDER BY l.date_borrowed DESC
        """)
        loans = mycursor.fetchall()

        if not loans:
            print("📭 No loan transactions yet.")
            return

        print("\n📋 All Loan Transactions:")
        for loan in loans:
            username, amount, interest, status, date_borrowed, due_date = loan
            print(f"User: {username} | Amount: ₦{amount} | Interest: ₦{interest} | Status: {status} | Borrowed: {date_borrowed.strftime('%Y-%m-%d')} | Due: {due_date.strftime('%Y-%m-%d')}")
            
            
    def admin_member_actions(self, member_id):
        while True:
            print(f"\n📂 Actions for Member ID: {member_id}")
            choice = input("""
1. View Profile
2. View Savings History
3. Approve/Reject Loan
4. View Loan Transaction & History
5. Back
> """)

            if choice == '1':
                self.view_member_profile(member_id)

            elif choice == '2':
                mycursor.execute("SELECT amount, date FROM transactions WHERE user_id=%s AND type='SAVING'", (member_id,))
                savings = mycursor.fetchall()
                if not savings:
                    print("No savings history found.")
                else:
                    print("\n💾 Savings History:")
                    for amt, date in savings:
                        print(f"Date: {date.strftime('%Y-%m-%d')} | Amount: ₦{amt}")

            elif choice == '3':
                mycursor.execute("""
                    SELECT loan_id, amount FROM loans
                    WHERE user_id = %s AND status = 'PENDING'
                """, (member_id,))
                loans = mycursor.fetchall()
                if not loans:
                    print("No pending loans for this member.")
                else:
                    for loan_id, amount in loans:
                        print(f"Loan ID: {loan_id} | Amount: ₦{amount}")
                        decision = input("Approve (A) or Reject (R)? ").strip().upper()
                        if decision == 'A':
                            mycursor.execute("UPDATE loans SET status='APPROVED' WHERE loan_id=%s", (loan_id,))
                        elif decision == 'R':
                            mycursor.execute("UPDATE loans SET status='REJECTED' WHERE loan_id=%s", (loan_id,))
                    mycon.commit()
                    print("Loan decisions updated.")

            elif choice == '4':
                mycursor.execute("""
                    SELECT amount, intrest, status, date_borrowed, due_date
                    FROM loans WHERE user_id=%s
                """, (member_id,))
                records = mycursor.fetchall()
                if not records:
                    print("No loan history found.")
                else:
                    print("\n📘 Loan History:")
                    for amt, intr, status, borrowed, due in records:
                        print(f"Amount: ₦{amt} | Interest: ₦{intr} | Status: {status} | Borrowed: {borrowed.strftime('%Y-%m-%d')} | Due: {due.strftime('%Y-%m-%d')}")

            elif choice == '5':
                break
            else:
                print("❌ Invalid option.")


#  MAIN FUNCTION 
def main():
    print("Welcome to FLO Cooperative System")
    while True:
        choice = input("\n1. Signup\n2. Login\n3. Exit\n> ")

        if choice == '1':
            username = input("Username: ")
            fname = input("First name: ")
            lname = input("Last name: ")
            address = input("Address: ")
            mobile = input("Mobile: ")
            dob_raw = input("DOB (dd-mm-yyyy): ")
            dob = datetime.datetime.strptime(dob_raw, '%d-%m-%Y').strftime('%Y-%m-%d')
            guarantor = input("Guarantor name: ")
            guarantor_phone = input("Guarantor phone: ")
            password = input("Password: ")

            user = User(username, password)
            user.signup(fname, lname, address, mobile, dob, guarantor, guarantor_phone)

        elif choice == '2':
            username = input("Username: ")
            password = input("Password: ")

            mycursor.execute("SELECT user_type FROM users WHERE username=%s", (username,))
            row = mycursor.fetchone()

            if not row:
                print("User not found.")
                continue

            user_type = row[0]

            if user_type == 'admin':
                admin = Admin(username, password)
                if admin.login():
                    print(f"\n✅ Welcome Admin {username}!")
                    while True:
                        a = input("""
What would you like to do?
1. View Pending Loans
2. List Members
3. Member Actions (View Profile, Approve Loans, History)
4. Logout
> """)

                        if a == '1':
                            admin.view_pending_loans()
                        elif a == '2':
                            admin.list_members()
                        elif a == '3':
                            member_id = input("Enter Member ID: ")
                            admin.admin_member_actions(member_id)
                        elif a == '4':
                            print("✅ You have successfully logged out.\n")
                            break
                        else:
                            print("❌ Invalid option.")


            else:
                member = Member(username, password)
                if member.user:
                    print(f"\n✅ Welcome back, {member.username}!")
                    while True:
                        print("🙋 What would you love to do today?")
                        m = input(""" 
1. Save Money
2. Apply for Loan
3. Repay Loan
4. Drop Feedback
5. View Transactions
6. View Loan History
7. View Loan Status
8. Logout
> """)
                        if m == '1':
                            amount = float(input("Amount: "))
                            member.save_money(amount)
                        elif m == '2':
                            amount = float(input("Loan amount: "))
                            member.apply_loan(amount)
                        elif m == '3':
                            amount = float(input("Repayment amount: "))
                            member.repay_loan(amount)
                        elif m == '4':
                            msg = input("Enter your feedback: ")
                            member.drop_feedback(msg)
                        elif m == '5':
                            member.view_transactions()
                        elif m == '6':
                            member.view_loan_history()
                        elif m == '7':
                            member.view_loan_status()
                        elif m == '8':
                            print("✅ You have successfully logged out. Goodbye!\n")
                            break
                        else:
                            print("Invalid choice.")
                else:
                    print("❌ Login failed. Incorrect username or password.")

        elif choice == '3':
            print("Goodbye!")
            break
        else:
            print("Invalid option.")

if __name__ == "__main__":
    main()




