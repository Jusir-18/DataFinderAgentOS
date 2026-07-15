import tornado.web
from models.permission import hash_password, get_connection


class BaseHandler(tornado.web.RequestHandler):
    """基础处理器，提供认证检查"""

    def get_current_user(self):
        """获取当前登录用户"""
        user_id = self.get_secure_cookie("user_id")
        if user_id:
            try:
                user_id = int(user_id)
                conn = get_connection()
                cursor = conn.cursor()
                cursor.execute(
                    "SELECT u.*, r.role_code, r.role_name FROM sys_user u "
                    "LEFT JOIN sys_role r ON u.role_id = r.id WHERE u.id = ? AND u.status = 1",
                    (user_id,)
                )
                user = cursor.fetchone()
                conn.close()
                if user:
                    return dict(user)
            except (ValueError, TypeError):
                pass
        return None

    def require_admin(self):
        """检查是否为管理员"""
        user = self.current_user
        if not user:
            self.redirect("/login")
            self.finish()
            return False
        if user['is_super'] != 1 and user['role_code'] != 'admin':
            self.clear_cookie("user_id")
            self.redirect("/login?error=无权访问，请使用管理员账号登录")
            self.finish()
            return False
        return True

    def initialize(self):
        """检查认证"""
        # 以下路径不需要认证
        exempt_paths = ['/login', '/register', '/logout', '/static']
        self._exempt = self.request.path in exempt_paths
        self._auth_checked = False

    def prepare(self):
        """在 get/post 之前检查认证（initialize 中不能调用 finish/redirect）"""
        if getattr(self, '_auth_checked', False):
            return
        self._auth_checked = True
        exempt_paths = ['/login', '/register', '/logout', '/static']
        if self.request.path not in exempt_paths:
            if not self.current_user:
                if self.request.method in ['GET', 'HEAD']:
                    self.redirect(f"/login?next={self.request.path}")
                    return
                else:
                    self.set_status(401)
                    self.write({"error": "Unauthorized"})
                    return


class LoginHandler(BaseHandler):
    def get(self):
        if self.current_user:
            self.redirect("/admin")
            return
        self.render("login.html", error="")

    def post(self):
        username = self.get_argument("username", "")
        password = self.get_argument("password", "")
        password_hash = hash_password(password)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT u.*, r.role_code FROM sys_user u LEFT JOIN sys_role r ON u.role_id = r.id WHERE u.username = ? AND u.password = ? AND u.status = 1",
            (username, password_hash)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            self.set_secure_cookie("user_id", str(user['id']))
            # 检查是否为管理员
            if user['is_super'] == 1 or user['role_code'] == 'admin':
                self.redirect("/admin")
            else:
                self.redirect("/chat")
        else:
            self.render("login.html", error="用户名或密码错误")


class LogoutHandler(BaseHandler):
    def get(self):
        self.clear_cookie("user_id")
        self.redirect("/login")

class RegisterHandler(BaseHandler):
    def get(self):
        if self.current_user:
            self.redirect("/admin")
            return
        self.render("register.html", error="")

    def post(self):
        username = self.get_argument("username", "").strip()
        password = self.get_argument("password", "")
        confirm = self.get_argument("confirm_password", "")
        nickname = self.get_argument("nickname", "").strip()
        email = self.get_argument("email", "").strip()

        if not username or not password:
            self.render("register.html", error="用户名和密码不能为空")
            return
        if password != confirm:
            self.render("register.html", error="两次密码输入不一致")
            return
        if len(password) < 6:
            self.render("register.html", error="密码长度至少6位")
            return

        from models.permission import hash_password, get_connection
        password_hash = hash_password(password)

        conn = get_connection()
        cursor = conn.cursor()
        try:
            # 默认角色ID为2（普通用户），自动注册的用户为普通用户
            cursor.execute(
                "INSERT INTO sys_user (username, password, nickname, email, role_id, status, is_super) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (username, password_hash, nickname or username, email, 2, 1, 0)
            )
            conn.commit()
            # 注册用户为普通用户，无权访问管理后台
            self.render("login.html", error="注册成功！您的账号需管理员开通权限后方可登录管理后台")
        except Exception as e:
            if "UNIQUE" in str(e):
                self.render("register.html", error="用户名已存在")
            else:
                self.render("register.html", error=f"注册失败: {str(e)}")
        finally:
            conn.close()

class AdminLoginHandler(BaseHandler):
    """后台管理员登录页面"""

    def get(self):
        if self.current_user:
            self.redirect("/admin")
            return
        self.render("admin/login.html", error=None)

    def post(self):
        username = self.get_argument("username", "")
        password = self.get_argument("password", "")
        from models.permission import hash_password, get_connection
        password_hash = hash_password(password)

        conn = get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "SELECT u.*, r.role_code FROM sys_user u LEFT JOIN sys_role r ON u.role_id = r.id WHERE u.username = ? AND u.password = ? AND u.status = 1",
            (username, password_hash)
        )
        user = cursor.fetchone()
        conn.close()

        if user:
            if user['is_super'] == 1 or user['role_code'] == 'admin':
                self.set_secure_cookie("user_id", str(user['id']))
                self.redirect("/admin")
            else:
                self.render("admin/login.html", error="该账号无权访问管理后台")
        else:
            self.render("admin/login.html", error="用户名或密码错误")
