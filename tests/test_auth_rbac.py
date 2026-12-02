import sys
import os
import json
import unittest
from datetime import datetime

# =====================================================================
# 1. Mock Frappe Environment for Unit Testing Business Logic & RBAC
# =====================================================================
class MockFrappeDB:
    def __init__(self):
        self.users = {}
        self.settings = {}
        # roles created by setup_rbac() on install/migrate
        self.roles = {r: True for r in ["RVTI Admin", "RVTI Employee", "RVTI Purchasing", "RVTI Warehousing", "RVTI Sales", "RVTI Accounting"]}
    def exists(self, doctype, name):
        if doctype == "User":
            return name in self.users
        if doctype == "Role":
            return name in self.roles
        return False

    def delete(self, doctype, filters=None):
        pass

    def get_value(self, doctype, name, fieldname):
        if doctype == "User" and name in self.users:
            return getattr(self.users[name], fieldname, None)
        return None

    def commit(self):
        pass

    def get_single_value(self, doctype, fieldname):
        return self.settings.get((doctype, fieldname))

    def set_single_value(self, doctype, fieldname, value):
        self.settings[(doctype, fieldname)] = value





class HasRole:
    def __init__(self, role):
        self.role = role
    def __eq__(self, other):
        if isinstance(other, HasRole):
            return self.role == other.role
        return self.role == other
    def __repr__(self):
        return repr(self.role)
    def __str__(self):
        return str(self.role)


class MockUserDoc:
    def __init__(self, **kwargs):
        self.email = kwargs.get("email")
        self.first_name = kwargs.get("first_name")
        self.full_name = kwargs.get("full_name", self.first_name)
        self.send_welcome_email = kwargs.get("send_welcome_email", 0)
        self.enabled = kwargs.get("enabled", 1)
        self.user_type = kwargs.get("user_type", "System User")
        self.roles = []
        self.password = None

    def insert(self, ignore_permissions=False):
        mock_frappe.db.users[self.email] = self
        return self

    def add_roles(self, *roles):
        for r in roles:
            if not any(getattr(x, "role", x) == r for x in self.roles):
                self.roles.append(HasRole(r))

    def append(self, fieldname, value):
        if fieldname == "roles":
            r_val = value.get("role") if isinstance(value, dict) else getattr(value, "role", value)
            self.roles.append(HasRole(r_val))

    def save(self, ignore_permissions=False):
        mock_frappe.db.users[self.email] = self
        return self

    def reload(self):
        pass


class MockFrappe:
    def __init__(self):
        self.db = MockFrappeDB()
        self.logs = []
        self.cleared_cache_for = []
        self.role_map = {}  # user -> list of roles, used by get_roles() in tests
        self.session = type("Session", (), {"user": "test.employee@rvti.com"})()
        self.PermissionError = PermissionError

    def clear_cache(self, user=None):
        self.cleared_cache_for.append(user)

    def throw(self, msg, exc=None):
        raise ValueError(msg)

    def set_user(self, user):
        self.session.user = user

    def new_doc(self, doctype):
        if doctype == "User":
            return MockUserDoc()
        return type("Doc", (), {"insert": lambda **k: None})()

    def get_doc(self, *args, **kwargs):
        if args and args[0] == "User" and len(args) > 1:
            return self.db.users.get(args[1], MockUserDoc(email=args[1]))
        return type("Doc", (), {"insert": lambda **k: None, "save": lambda **k: None, "add_roles": lambda *r: None})()

    def delete_doc(self, doctype, name, force=False, ignore_permissions=False):
        if doctype == "User" and name in self.db.users:
            del self.db.users[name]

    def get_all(self, doctype, filters=None, pluck=None):
        return []

    def get_value(self, doctype, name, fieldname):
        user = self.db.users.get(name)
        if user:
            return getattr(user, fieldname, None)
        return None

    def get_roles(self, user=None):
        target = user or getattr(self.session, "user", None)
        if target in self.role_map:
            return self.role_map[target]
        if target == "employee@rvti.com":
            return ["RVTI Employee"]
        return ["Administrator", "RVTI Admin"]

    def log_error(self, title, message):
        self.logs.append({"title": title, "message": message, "timestamp": datetime.now()})

    def whitelist(self, allow_guest=False):
        def decorator(f):
            return f
        return decorator


mock_frappe = MockFrappe()
sys.modules['frappe'] = mock_frappe

# Mock frappe.utils.password
password_module = type("PasswordModule", (), {})()
def mock_update_password(user, pwd):
    if user in mock_frappe.db.users:
        mock_frappe.db.users[user].password = f"hashed_{pwd}"
password_module.update_password = mock_update_password
sys.modules['frappe.utils.password'] = password_module


# =====================================================================
# 2. Import auth methods to test
# =====================================================================
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'inventory_app')))
from inventory_app import auth
from inventory_app.auth import (
    register_user, on_login, on_logout, set_user_role, delete_user,
    RBAC_MATRIX, permission_rows, require_role, has_any_role, set_session_timeout, SESSION_TIMEOUT,
    ROLE_ADMIN, ROLE_EMPLOYEE, ROLE_PURCHASING, ROLE_WAREHOUSING, ROLE_SALES, ROLE_ACCOUNTING, BUSINESS_ROLES,
)


# =====================================================================
# 3. Unit Test Suite for Login, Register & RBAC
# =====================================================================
class TestRVTIAuthAndRBAC(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.users.clear()
        mock_frappe.db.settings.clear()
        mock_frappe.logs.clear()
        mock_frappe.cleared_cache_for.clear()
        mock_frappe.role_map.clear()
        mock_frappe.session.user = "test.employee@rvti.com"

    # ── Test 1: Successful Registration & Automatic Role Assignment ──
    def test_01_registration_and_rbac_role_assignment(self):
        print("\n[TEST 1] Registering new user 'Juan Dela Cruz'...")
        result = register_user(
            full_name="Juan Dela Cruz",
            email="juan.delacruz@rvti.com",
            password="StrongPassword123!"
        )

        # 1. Assert API returned success
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["user"], "juan.delacruz@rvti.com")
        print("  -> Status: SUCCESS")

        # 2. Assert User document was created in DB
        self.assertTrue(mock_frappe.db.exists("User", "juan.delacruz@rvti.com"))
        user = mock_frappe.db.users["juan.delacruz@rvti.com"]
        self.assertEqual(user.first_name, "Juan Dela Cruz")
        self.assertEqual(user.enabled, 1)
        self.assertEqual(user.user_type, "System User")
        print("  -> User Account: Created as System User")

        # 3. Assert Password was securely updated
        self.assertTrue(user.password.startswith("hashed_"))
        print("  -> Password: Securely hashed & stored")

        # 4. Assert RBAC Role Assignment: 'RVTI Employee'
        self.assertIn("RVTI Employee", user.roles)
        print(f"  -> RBAC Role Assigned: {user.roles} (Auto-assigned RVTI Employee)")

    # ── Test 2: Duplicate Email Validation ──
    def test_02_registration_rejects_duplicate_email(self):
        print("\n[TEST 2] Testing duplicate registration prevention...")
        register_user("Maria Santos", "maria@rvti.com", "Password123!")
        
        with self.assertRaises(ValueError) as ctx:
            register_user("Maria Santos Copy", "maria@rvti.com", "Password456!")
        
        self.assertIn("already exists", str(ctx.exception))
        print("  -> Duplicate email correctly blocked: " + str(ctx.exception))

    # ── Test 3: Blank Field Validation ──
    def test_03_registration_validates_required_fields(self):
        print("\n[TEST 3] Testing empty field validations...")
        with self.assertRaises(ValueError):
            register_user("", "test@rvti.com", "Password123!")
        with self.assertRaises(ValueError):
            register_user("Test Name", "", "Password123!")
        with self.assertRaises(ValueError):
            register_user("Test Name", "test@rvti.com", "")
        print("  -> Blank Name/Email/Password properly validated & rejected")

    # ── Test 4: Login Audit Logging Hook ──
    def test_04_login_audit_hook(self):
        print("\n[TEST 4] Testing login audit log hook...")
        login_manager = type("LoginManager", (), {"user": "juan.delacruz@rvti.com"})()
        on_login(login_manager)

        self.assertEqual(len(mock_frappe.logs), 1)
        self.assertEqual(mock_frappe.logs[0]["title"], "[RVTI] User Login")
        self.assertIn("juan.delacruz@rvti.com", mock_frappe.logs[0]["message"])
        print(f"  -> Audit Log recorded: {mock_frappe.logs[0]['title']} for '{login_manager.user}'")

    # ── Test 5: Logout Audit Logging Hook ──
    def test_05_logout_audit_hook(self):
        print("\n[TEST 5] Testing logout audit log hook...")
        on_logout()

        self.assertEqual(len(mock_frappe.logs), 1)
        self.assertEqual(mock_frappe.logs[0]["title"], "[RVTI] User Logout")
        self.assertIn("test.employee@rvti.com", mock_frappe.logs[0]["message"])
        print(f"  -> Audit Log recorded: {mock_frappe.logs[0]['title']}")

    # ── Test 6: DocType permission files match the RBAC matrix ──
    def test_06_doctype_permissions_matrix(self):
        print("\n[TEST 6] Checking DocType permission files against the RBAC matrix...")
        base_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'inventory_app', 'inventory_app', 'rvti_inventory_app', 'doctype'))
        checked = []
        for doctype in RBAC_MATRIX:
            folder = doctype.lower().replace(" ", "_")
            json_path = os.path.join(base_dir, folder, f"{folder}.json")
            if not os.path.exists(json_path):
                continue  # this DocType is built in a later step
            with open(json_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.assertEqual(data.get("permissions"), permission_rows(doctype),
                             f"{doctype}: permissions in the .json are out of date. Run scripts/sync_doctype_permissions.py")
            perms = {p["role"]: p for p in data["permissions"]}
            self.assertEqual(perms[ROLE_ADMIN].get("delete"), 1, f"{doctype}: Admin should have full access")
            self.assertNotIn(ROLE_EMPLOYEE, perms, f"{doctype}: a new user (RVTI Employee) must have no access")
            checked.append(doctype)
        self.assertGreaterEqual(len(checked), 5)
        print(f"  -> {len(checked)} DocTypes match the matrix: {', '.join(checked)} [PASS]")

    # ── Test 7: Role Modification UI/API Replaces Current Role ──
    def test_07_set_user_role_replaces_role(self):
        print("\n[TEST 7] Testing role switching/replacement in set_user_role...")
        # 1. Register user with initial role 'RVTI Employee'
        register_user("Ana Reyes", "ana.reyes@rvti.com", "Password123!", role="RVTI Employee")
        user = mock_frappe.db.users["ana.reyes@rvti.com"]
        emp_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertIn("RVTI Employee", emp_roles)
        self.assertNotIn("RVTI Admin", emp_roles)

        # 2. Switch role via set_user_role to 'RVTI Admin'
        result = set_user_role("ana.reyes@rvti.com", "RVTI Admin")
        self.assertEqual(result["status"], "success")
        self.assertIn("RVTI Admin", result["roles"])
        self.assertNotIn("RVTI Employee", result["roles"])

        # 3. Verify user doc reflects role replacement
        updated_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertIn("RVTI Admin", updated_roles)
        self.assertNotIn("RVTI Employee", updated_roles)
        print("  -> Previous role 'RVTI Employee' was successfully replaced with 'RVTI Admin' [PASS]")

    # ── Test 8: Hard Delete User & Successful Re-registration ──
    def test_08_delete_user_and_re_register(self):
        print("\n[TEST 8] Testing user deletion and email re-registration...")
        # 1. Register user
        register_user("Carlos Mendoza", "carlos.mendoza@rvti.com", "InitialPass123!")
        self.assertTrue(mock_frappe.db.exists("User", "carlos.mendoza@rvti.com"))

        # 2. Delete user via delete_user API
        del_result = delete_user("carlos.mendoza@rvti.com")
        self.assertEqual(del_result["status"], "success")
        self.assertFalse(mock_frappe.db.exists("User", "carlos.mendoza@rvti.com"))
        print("  -> User 'carlos.mendoza@rvti.com' deleted successfully from database")

        # 3. Re-register the exact same email (should NOT fail with 'already exists')
        re_result = register_user("Carlos Mendoza", "carlos.mendoza@rvti.com", "NewPassword456!", role="RVTI Admin")
        self.assertEqual(re_result["status"], "success")
        self.assertTrue(mock_frappe.db.exists("User", "carlos.mendoza@rvti.com"))
        re_user = mock_frappe.db.users["carlos.mendoza@rvti.com"]
        self.assertIn("RVTI Admin", [getattr(r, "role", r) for r in re_user.roles])
        print("  -> Exact same email re-registered successfully with role 'RVTI Admin' [PASS]")

    # ── Test 9: RVTI Employee CANNOT Add Users ──
    def test_09_employee_cannot_add_user(self):
        print("\n[TEST 9] Testing that RVTI Employee cannot add users...")
        mock_frappe.session.user = "employee@rvti.com"
        with self.assertRaises(ValueError) as ctx:
            register_user("New Person", "newperson@rvti.com", "Password123!", role="RVTI Employee")
        self.assertIn("Only Admins can add new users", str(ctx.exception))
        mock_frappe.session.user = "Administrator"
        print("  -> Logged-in RVTI Employee correctly blocked from adding users [PASS]")

    # ── Test 10: Guest Self-Registration Defaults to RVTI Employee ──
    def test_10_guest_self_registration_always_defaults_to_employee(self):
        print("\n[TEST 10] Testing guest self-registration defaults strictly to RVTI Employee...")
        mock_frappe.session.user = "Guest"
        # Guest attempts to self-register with role="RVTI Admin"
        res = register_user("Guest Hacker", "hacker@rvti.com", "SecretPass123!", role="RVTI Admin")
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["role"], "RVTI Employee")
        user = mock_frappe.db.users["hacker@rvti.com"]
        user_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertIn("RVTI Employee", user_roles)
        self.assertNotIn("RVTI Admin", user_roles)
        mock_frappe.session.user = "Administrator"
        print("  -> Guest self-registration strictly enforced role 'RVTI Employee' [PASS]")

    # ── Test 11: RVTI Admin Automatically Granted System Manager (Default Administrator) ──
    def test_11_rvti_admin_gets_system_manager_abilities(self):
        print("\n[TEST 11] Testing that RVTI Admin receives System Manager (default Administrator abilities)...")
        mock_frappe.session.user = "Administrator"
        # 1. Register with RVTI Admin
        res = register_user("Manager User", "manager@rvti.com", "ManagerPass123!", role="RVTI Admin")
        self.assertEqual(res["status"], "success")
        mgr_user = mock_frappe.db.users["manager@rvti.com"]
        mgr_roles = [getattr(r, "role", r) for r in mgr_user.roles]
        self.assertIn("RVTI Admin", mgr_roles)
        self.assertIn("System Manager", mgr_roles)
        print("  -> User with RVTI Admin automatically received 'System Manager' [PASS]")

        # 2. Switch role via set_user_role to RVTI Admin
        register_user("Juan Dela Cruz", "juan.delacruz@rvti.com", "Password123!", role="RVTI Employee")
        set_user_role("juan.delacruz@rvti.com", "RVTI Admin")
        juan = mock_frappe.db.users["juan.delacruz@rvti.com"]
        juan_roles = [getattr(r, "role", r) for r in juan.roles]
        self.assertIn("RVTI Admin", juan_roles)
        self.assertIn("System Manager", juan_roles)
        print("  -> Promoted RVTI Admin also received 'System Manager' via set_user_role [PASS]")

    # ── Test 12: Admin can create an account for each job role, but only RVTI roles ──
    def test_12_admin_can_assign_each_job_role(self):
        print("\n[TEST 12] Admin creating accounts for each job role...")
        mock_frappe.session.user = "Administrator"
        for i, role in enumerate(BUSINESS_ROLES):
            res = register_user(f"User {i}", f"user{i}@rvti.com", "Password123!", role=role)
            self.assertEqual(res["role"], role)
            roles = [getattr(r, "role", r) for r in mock_frappe.db.users[f"user{i}@rvti.com"].roles]
            self.assertIn(role, roles)
        with self.assertRaises(ValueError):
            register_user("Odd Role", "odd@rvti.com", "Password123!", role="System Manager")
        print("  -> Four job roles assignable; non-RVTI role rejected [PASS]")

    # ── Test 13: Guests can never pick a job role ──
    def test_13_guest_cannot_pick_job_role(self):
        print("\n[TEST 13] Guest tries to self-register as Head of Purchasing...")
        mock_frappe.session.user = "Guest"
        res = register_user("Sneaky", "sneaky@rvti.com", "Password123!", role=ROLE_PURCHASING)
        self.assertEqual(res["role"], ROLE_EMPLOYEE)
        print("  -> Guest was given RVTI Employee only [PASS]")

    # ── Test 14: Who can do what (matrix) ──
    def test_14_permission_matrix_follows_the_agreed_roles(self):
        print("\n[TEST 14] Checking the agreed permissions...")
        m = RBAC_MATRIX
        # Purchasing: POs, GRNs, inventory
        self.assertIn("c", m["RVTI Purchase Order"][ROLE_PURCHASING])
        self.assertIn("c", m["RVTI GRN"][ROLE_PURCHASING])
        self.assertIn("w", m["RVTI Item"][ROLE_PURCHASING])
        self.assertNotIn(ROLE_PURCHASING, m["RVTI Sales Invoice"])
        # Warehousing: inventory records only. No GRN, no PO, no invoices
        self.assertIn("w", m["RVTI Item"][ROLE_WAREHOUSING])
        for dt in ("RVTI GRN", "RVTI Purchase Order", "RVTI Sales Invoice"):
            self.assertNotIn(ROLE_WAREHOUSING, m[dt], f"Warehousing must not touch {dt}")
        # Sales and Accounting both create invoices; Accounting is not read-only
        self.assertIn("c", m["RVTI Sales Invoice"][ROLE_SALES])
        self.assertIn("c", m["RVTI Sales Invoice"][ROLE_ACCOUNTING])
        # Sales can check stock but not change it
        self.assertEqual(m["RVTI Item"][ROLE_SALES], "r")
        # Sales cannot see purchasing documents
        for dt in ("RVTI Purchase Order", "RVTI GRN", "RVTI Supplier"):
            self.assertNotIn(ROLE_SALES, m[dt])
        # Nobody but Admin can delete an invoice, a GRN or a stock log
        for dt in ("RVTI Sales Invoice", "RVTI GRN", "RVTI Stock Entry"):
            for role, flags in m[dt].items():
                if role != ROLE_ADMIN:
                    self.assertNotIn("d", flags, f"{role} must not delete {dt}")
        print("  -> Matrix matches the agreed roles [PASS]")

    # ── Test 15: require_role blocks the wrong role ──
    def test_15_require_role(self):
        print("\n[TEST 15] Testing require_role()...")
        mock_frappe.role_map["head.purchasing@rvti.com"] = [ROLE_PURCHASING]
        mock_frappe.role_map["officer@rvti.com"] = [ROLE_WAREHOUSING]
        mock_frappe.session.user = "head.purchasing@rvti.com"
        require_role(ROLE_PURCHASING)  # no error
        mock_frappe.session.user = "officer@rvti.com"
        with self.assertRaises(ValueError) as ctx:  # the mock's frappe.throw raises ValueError
            require_role(ROLE_PURCHASING)
        self.assertIn("Head of Purchasing", str(ctx.exception))
        mock_frappe.session.user = "Administrator"
        require_role(ROLE_PURCHASING)  # Administrator always passes
        self.assertTrue(has_any_role(ROLE_SALES, user="Administrator"))
        print("  -> Right role passes, wrong role blocked, Administrator passes [PASS]")

    # ── Test 16: Logout clears cached data ──
    def test_16_logout_clears_cache(self):
        print("\n[TEST 16] Logout clears the user's cache...")
        mock_frappe.session.user = "juan@rvti.com"
        on_logout()
        self.assertEqual(mock_frappe.cleared_cache_for, ["juan@rvti.com"])
        print("  -> Cache cleared for the logged-out user [PASS]")

    # ── Test 17: Session timeout is set once and does not override a custom value ──
    def test_17_session_timeout(self):
        print("\n[TEST 17] Testing the 15-minute idle timeout setting...")
        key = ("System Settings", "session_expiry")
        mock_frappe.db.settings[key] = "06:00"  # Frappe default
        set_session_timeout()
        self.assertEqual(mock_frappe.db.settings[key], SESSION_TIMEOUT)
        mock_frappe.db.settings[key] = "01:00"  # someone chose a custom value
        set_session_timeout()
        self.assertEqual(mock_frappe.db.settings[key], "01:00")
        print("  -> Default replaced with 15 minutes; custom value left alone [PASS]")


if __name__ == '__main__':
    print("=" * 65)
    print("      RVTI INVENTORY APP: AUTH & RBAC VERIFICATION SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)
