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
        # 4 official roles created by setup_rbac() on install/migrate
        self.roles = {
            r: True for r in [
                "Head of Purchasing",
                "Warehousing Officer",
                "Head of Sales",
                "Head of Accounting",
            ]
        }

    def exists(self, doctype, name):
        if doctype == "User":
            return name in self.users
        if doctype == "Role":
            return name in self.roles
        return False

    def delete(self, doctype, filters=None):
        if doctype == "Role" and filters:
            self.roles.pop(filters, None)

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
        self.session = type("Session", (), {"user": "test.user@rvti.com"})()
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
        elif doctype == "Role" and name in self.db.roles:
            del self.db.roles[name]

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
        if target == "unassigned@rvti.com":
            return []
        return ["Administrator", "Head of Purchasing"]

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
    ROLE_ADMIN, ROLE_PURCHASING, ROLE_WAREHOUSING, ROLE_SALES, ROLE_ACCOUNTING,
    BUSINESS_ROLES, ASSIGNABLE_ROLES, get_rvti_users, update_user_roles, remove_user_role,
    hide_unused_roles, show_frappe_roles, PROTECTED_FRAPPE_ROLES,
)


# =====================================================================
# 3. Unit Test Suite for Login, Register & RBAC (5 Roles)
# =====================================================================
class TestRVTIAuthAndRBAC(unittest.TestCase):

    def setUp(self):
        mock_frappe.db.users.clear()
        mock_frappe.db.settings.clear()
        mock_frappe.logs.clear()
        mock_frappe.cleared_cache_for.clear()
        mock_frappe.role_map.clear()
        mock_frappe.session.user = "test.user@rvti.com"

    # ── Test 1: Successful Registration & Unassigned Default ──
    def test_01_registration_and_unassigned_default(self):
        print("\n[TEST 1] Registering new user 'Juan Dela Cruz'...")
        result = register_user(
            full_name="Juan Dela Cruz",
            email="juan.delacruz@rvti.com",
            password="StrongPassword123!"
        )

        # 1. Assert API returned success
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["user"], "juan.delacruz@rvti.com")
        self.assertEqual(result["role"], "Unassigned")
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

        # 4. Assert no RVTI role assigned yet (strictly 4 roles exist)
        self.assertEqual(len(ASSIGNABLE_ROLES), 4)
        self.assertEqual(user.roles, [])
        print(f"  -> RBAC Roles Assigned: {user.roles} (Unassigned until Head of Purchasing assigns 1 of 4 roles)")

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
        self.assertIn("test.user@rvti.com", mock_frappe.logs[0]["message"])
        print(f"  -> Audit Log recorded: {mock_frappe.logs[0]['title']}")

    # ── Test 6: DocType permission files match the RBAC matrix (5 roles only) ──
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
            self.assertNotIn("RVTI Employee", perms, f"{doctype}: RVTI Employee must not exist")
            checked.append(doctype)
        self.assertGreaterEqual(len(checked), 5)
        print(f"  -> {len(checked)} DocTypes match the 4-role matrix: {', '.join(checked)} [PASS]")

    # ── Test 7: Role Modification UI/API Replaces Current Role ──
    def test_07_set_user_role_replaces_role(self):
        print("\n[TEST 7] Testing role switching/replacement in set_user_role...")
        # 1. Register user with initial role 'Head of Sales'
        register_user("Ana Reyes", "ana.reyes@rvti.com", "Password123!", role=ROLE_SALES)
        user = mock_frappe.db.users["ana.reyes@rvti.com"]
        init_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertIn(ROLE_SALES, init_roles)
        self.assertNotIn(ROLE_PURCHASING, init_roles)

        # 2. Switch role via set_user_role to 'Head of Purchasing'
        result = set_user_role("ana.reyes@rvti.com", ROLE_PURCHASING)
        self.assertEqual(result["status"], "success")
        self.assertIn(ROLE_PURCHASING, result["roles"])
        self.assertNotIn(ROLE_SALES, result["roles"])

        # 3. Verify user doc reflects role replacement
        updated_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertIn(ROLE_PURCHASING, updated_roles)
        self.assertNotIn(ROLE_SALES, updated_roles)
        print("  -> Previous role 'Head of Sales' was successfully replaced with 'Head of Purchasing' [PASS]")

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
        re_result = register_user("Carlos Mendoza", "carlos.mendoza@rvti.com", "NewPassword456!", role=ROLE_ADMIN)
        self.assertEqual(re_result["status"], "success")
        self.assertTrue(mock_frappe.db.exists("User", "carlos.mendoza@rvti.com"))
        re_user = mock_frappe.db.users["carlos.mendoza@rvti.com"]
        self.assertIn(ROLE_ADMIN, [getattr(r, "role", r) for r in re_user.roles])
        print("  -> Exact same email re-registered successfully with role 'RVTI Admin' [PASS]")

    # ── Test 9: Non-Admin CANNOT Add Users ──
    def test_09_non_admin_cannot_add_user(self):
        print("\n[TEST 9] Testing that non-admin user cannot add users...")
        mock_frappe.session.user = "unassigned@rvti.com"
        with self.assertRaises(ValueError) as ctx:
            register_user("New Person", "newperson@rvti.com", "Password123!", role=ROLE_SALES)
        self.assertIn("Only Admins can add new users", str(ctx.exception))
        mock_frappe.session.user = "Administrator"
        print("  -> Non-admin user correctly blocked from adding users [PASS]")

    # ── Test 10: Guest Self-Registration Starts Unassigned (No Role) ──
    def test_10_guest_self_registration_starts_unassigned(self):
        print("\n[TEST 10] Testing guest self-registration defaults strictly to Unassigned...")
        mock_frappe.session.user = "Guest"
        # Guest attempts to self-register with role="RVTI Admin"
        res = register_user("Guest Hacker", "hacker@rvti.com", "SecretPass123!", role=ROLE_ADMIN)
        self.assertEqual(res["status"], "success")
        self.assertEqual(res["role"], "Unassigned")
        user = mock_frappe.db.users["hacker@rvti.com"]
        user_roles = [getattr(r, "role", r) for r in user.roles]
        self.assertEqual(user_roles, [])
        mock_frappe.session.user = "Administrator"
        print("  -> Guest self-registration strictly enforced Unassigned (no roles) [PASS]")

    # ── Test 11: RVTI Admin Automatically Granted System Manager (Default Administrator) ──
    def test_11_rvti_admin_gets_system_manager_abilities(self):
        print("\n[TEST 11] Testing that RVTI Admin receives System Manager (default Administrator abilities)...")
        mock_frappe.session.user = "Administrator"
        # 1. Register with RVTI Admin
        res = register_user("Manager User", "manager@rvti.com", "ManagerPass123!", role=ROLE_ADMIN)
        self.assertEqual(res["status"], "success")
        mgr_user = mock_frappe.db.users["manager@rvti.com"]
        mgr_roles = [getattr(r, "role", r) for r in mgr_user.roles]
        self.assertIn(ROLE_ADMIN, mgr_roles)
        self.assertIn("System Manager", mgr_roles)
        print("  -> User with RVTI Admin automatically received 'System Manager' [PASS]")

        # 2. Switch role via set_user_role to RVTI Admin
        register_user("Juan Dela Cruz", "juan.delacruz@rvti.com", "Password123!")
        set_user_role("juan.delacruz@rvti.com", ROLE_ADMIN)
        juan = mock_frappe.db.users["juan.delacruz@rvti.com"]
        juan_roles = [getattr(r, "role", r) for r in juan.roles]
        self.assertIn(ROLE_ADMIN, juan_roles)
        self.assertIn("System Manager", juan_roles)
        print("  -> Promoted RVTI Admin also received 'System Manager' via set_user_role [PASS]")

    # ── Test 12: Admin can create an account for each job role, and rejects RVTI Employee ──
    def test_12_admin_can_assign_each_job_role(self):
        print("\n[TEST 12] Admin creating accounts for each of the 4 department roles...")
        mock_frappe.session.user = "Administrator"
        for i, role in enumerate(BUSINESS_ROLES):
            res = register_user(f"User {i}", f"user{i}@rvti.com", "Password123!", role=role)
            self.assertEqual(res["role"], role)
            roles = [getattr(r, "role", r) for r in mock_frappe.db.users[f"user{i}@rvti.com"].roles]
            self.assertIn(role, roles)
        with self.assertRaises(ValueError):
            register_user("Legacy Role", "legacy@rvti.com", "Password123!", role="RVTI Employee")
        with self.assertRaises(ValueError):
            register_user("Odd Role", "odd@rvti.com", "Password123!", role="System Manager")
        print("  -> 4 department roles assignable; RVTI Employee & non-RVTI roles rejected [PASS]")

    # ── Test 13: Guests can never pick a job role ──
    def test_13_guest_cannot_pick_job_role(self):
        print("\n[TEST 13] Guest tries to self-register as Head of Purchasing...")
        mock_frappe.session.user = "Guest"
        res = register_user("Sneaky", "sneaky@rvti.com", "Password123!", role=ROLE_PURCHASING)
        self.assertEqual(res["role"], "Unassigned")
        print("  -> Guest was left Unassigned [PASS]")

    # ── Test 14: Who can do what (matrix) ──
    def test_14_permission_matrix_follows_the_agreed_roles(self):
        print("\n[TEST 14] Checking the agreed permissions...")
        m = RBAC_MATRIX
        # Head of Purchasing: full access across all DocTypes
        self.assertIn("c", m["RVTI Purchase Order"][ROLE_PURCHASING])
        self.assertIn("c", m["RVTI Goods Received Note"][ROLE_PURCHASING])
        self.assertIn("w", m["RVTI Item"][ROLE_PURCHASING])
        self.assertIn("d", m["RVTI Sales Invoice"][ROLE_PURCHASING])
        # Warehousing: inventory records only. No GRN, no PO, no invoices
        self.assertIn("w", m["RVTI Item"][ROLE_WAREHOUSING])
        for dt in ("RVTI Goods Received Note", "RVTI Purchase Order", "RVTI Sales Invoice"):
            self.assertNotIn(ROLE_WAREHOUSING, m[dt], f"Warehousing must not touch {dt}")
        # Sales and Accounting both create invoices; Accounting is not read-only
        self.assertIn("c", m["RVTI Sales Invoice"][ROLE_SALES])
        self.assertIn("c", m["RVTI Sales Invoice"][ROLE_ACCOUNTING])
        # Sales can check stock but not change it
        self.assertEqual(m["RVTI Item"][ROLE_SALES], "r")
        # Sales cannot see purchasing documents
        for dt in ("RVTI Purchase Order", "RVTI Goods Received Note", "RVTI Supplier"):
            self.assertNotIn(ROLE_SALES, m[dt])
        # Nobody except Head of Purchasing (Full Access) can delete an invoice, a GRN or a stock log
        for dt in ("RVTI Sales Invoice", "RVTI Goods Received Note", "RVTI Stock Entry"):
            for role, flags in m[dt].items():
                if role != ROLE_PURCHASING:
                    self.assertNotIn("d", flags, f"{role} must not delete {dt}")
        print("  -> Matrix matches the agreed 4 roles [PASS]")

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

    # ── Test 18: The role list shows only the four RVTI roles ──
    def test_18_only_the_four_rvti_roles_are_listed(self):
        print("\n[TEST 18] The roles page lists only the 4 RVTI roles, not Frappe's built-in ones...")
        frappe_roles = ["System Manager", "Accounts User", "Desk User", "Sales Manager", "Purchase User", "All", "Guest"]

        def fake_get_all(doctype, filters=None, fields=None, order_by=None, pluck=None):
            if doctype == "User":
                return [{"name": "ana@rvti.com", "full_name": "Ana", "first_name": "Ana", "enabled": 1, "user_type": "System User"}]
            if doctype == "Has Role":
                return [{"role": r} for r in frappe_roles + [ROLE_SALES]]
            if doctype == "Role":
                return [{"name": r, "is_custom": 0} for r in frappe_roles]
            return []

        original = mock_frappe.get_all
        mock_frappe.get_all = fake_get_all
        try:
            mock_frappe.session.user = "Administrator"
            data = get_rvti_users()
        finally:
            mock_frappe.get_all = original
        self.assertEqual(sorted(data["all_roles"]), sorted(ASSIGNABLE_ROLES))
        self.assertEqual(len(data["all_roles"]), 4)
        self.assertEqual(data["users"][0]["roles"], [ROLE_SALES])
        self.assertEqual(data["users"][0]["rvti_role"], ROLE_SALES)
        print("  -> 4 roles listed; Frappe's own roles hidden from the list and from user badges [PASS]")

    # ── Test 19: Only RVTI roles can be assigned ──
    def test_19_non_rvti_roles_cannot_be_assigned(self):
        print("\n[TEST 19] Assigning a non-RVTI role is refused...")
        mock_frappe.session.user = "Administrator"
        register_user("Ana Reyes", "ana.reyes@rvti.com", "Secret123!")
        for bad in ("System Manager", "Accounts User", "Desk User"):
            with self.assertRaises(ValueError, msg=bad):
                set_user_role("ana.reyes@rvti.com", bad)
        with self.assertRaises(ValueError):
            update_user_roles("ana.reyes@rvti.com", json.dumps([ROLE_SALES, "System Manager"]))
        with self.assertRaises(ValueError):
            remove_user_role("ana.reyes@rvti.com", "Accounts User")
        set_user_role("ana.reyes@rvti.com", ROLE_SALES)  # a real RVTI role still works
        print("  -> Frappe roles refused in set, update and remove; RVTI roles still work [PASS]")

    # ── Test 20: Frappe's unused roles are hidden (disabled), never deleted ──
    def test_20_unused_frappe_roles_are_disabled_not_deleted(self):
        print("\n[TEST 20] Unused Frappe roles are disabled, protected ones and RVTI roles are left alone...")
        roles = {n: {"is_custom": 0, "disabled": 0} for n in
                 ["Accounts User", "Sales User", "Maintenance User", "System Manager", "Desk User", "Guest", "All", "Administrator"]}
        for n in ASSIGNABLE_ROLES:
            roles[n] = {"is_custom": 1, "disabled": 0}
        calls = []

        def fake_get_all(doctype, filters=None, pluck=None, **kw):
            skip = set(filters["name"][1]) if filters and "name" in filters else set()
            return [n for n, r in roles.items()
                    if r["is_custom"] == filters["is_custom"] and r["disabled"] == filters["disabled"] and n not in skip]

        def fake_set_value(doctype, name, field, value):
            calls.append((name, field, value))
            roles[name][field] = value

        orig_get_all, orig_set = mock_frappe.get_all, getattr(mock_frappe.db, "set_value", None)
        mock_frappe.get_all, mock_frappe.db.set_value = fake_get_all, fake_set_value
        try:
            hidden = hide_unused_roles()
            self.assertEqual(sorted(hidden), ["Accounts User", "Maintenance User", "Sales User"])
            for n in list(PROTECTED_FRAPPE_ROLES) + list(ASSIGNABLE_ROLES):
                if n in roles:
                    self.assertEqual(roles[n]["disabled"], 0, n)
            self.assertTrue(all(field == "disabled" and value == 1 for _, field, value in calls))
            self.assertEqual(sorted(show_frappe_roles()), ["Accounts User", "Maintenance User", "Sales User"])
            self.assertTrue(all(r["disabled"] == 0 for r in roles.values()))
        finally:
            mock_frappe.get_all = orig_get_all
            if orig_set is None:
                del mock_frappe.db.set_value
            else:
                mock_frappe.db.set_value = orig_set
        print("  -> 3 unused roles disabled, protected and RVTI roles untouched, and it can be undone [PASS]")


if __name__ == '__main__':
    print("=" * 65)
    print("      RVTI INVENTORY APP: AUTH & RBAC VERIFICATION SUITE")
    print("=" * 65)
    unittest.main(verbosity=2)
