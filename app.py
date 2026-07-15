import sys
import os
import tornado.web

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(__file__))

from handlers.auth import LoginHandler, LogoutHandler, RegisterHandler, AdminLoginHandler
from handlers.admin import AdminHandler
from handlers.user import UserHandler, UserDetailHandler
from handlers.role import RoleHandler, RoleFunctionsHandler, AllFunctionsHandler
from handlers.function import FunctionHandler, FunctionTreeHandler
from handlers.menu import MenuHandler, MenuPreviewHandler
from handlers.watch_source import WatchSourceHandler, WatchSourceDetailHandler
from handlers.watch import WatchHandler, WatchCollectHandler, WatchResultsHandler
from handlers.model_engine import ModelEngineHandler, ModelEngineDetailHandler, ModelEngineSSEHandler, ModelEngineStatsHandler
from handlers.data_warehouse import DataWarehouseHandler, DataWarehouseDetailHandler, DataWarehouseSSEHandler
from handlers.digital_employee import DigitalEmployeeHandler, DigitalEmployeeDetailHandler, DigitalEmployeeCRUDHandler, DigitalEmployeeSSETestHandler
from handlers.digital_employee import DigitalEmployeeUploadHandler
from handlers.user_chat import UserChatHandler, ChatConversationHandler, ChatSSEHandler
from models.permission import init_all

# 初始化数据库
init_all()

settings = {
    "template_path": os.path.join(os.path.dirname(__file__), "templates"),
    "static_path": os.path.join(os.path.dirname(__file__), "static"),
    "cookie_secret": "c4f2e8a1b3d5e7f9a2c4d6e8f0a1b3c5d7e9f2a4b6c8d0e1f3a5b7c9d1e3f5",
    "login_url": "/login",
    "xsrf_cookies": True,
}

class RootHandler(tornado.web.RequestHandler):
    def get(self):
        # Check if user is logged in
        user_id = self.get_secure_cookie("user_id")
        if user_id:
            self.redirect("/admin")
        else:
            self.redirect("/login")


app = tornado.web.Application([
    # 根路由
    (r"/", RootHandler),
    
    # 认证相关
    (r"/login", LoginHandler),
    (r"/register", RegisterHandler),
    (r"/logout", LogoutHandler),
    
    # 后台管理页面
    (r"/admin$", AdminHandler),
    (r"/admin/", AdminHandler),
    (r"/admin/login", AdminLoginHandler),
    
    # 用户管理
    (r"/admin/user", UserHandler),
    (r"/admin/user/detail", UserDetailHandler),
    
    # 角色管理
    (r"/admin/role", RoleHandler),
    (r"/admin/role/functions", RoleFunctionsHandler),
    (r"/admin/role/all-functions", AllFunctionsHandler),
    
    # 功能管理
    (r"/admin/function", FunctionHandler),
    (r"/admin/function/tree", FunctionTreeHandler),
    (r"/admin/function/detail", FunctionTreeHandler),
    
    # 菜单管理
    (r"/admin/menu", MenuHandler),
    (r"/admin/menu/preview", MenuPreviewHandler),
    
    # 瞭望源管理
    (r"/admin/watch-source", WatchSourceHandler),
    (r"/admin/watch-source/detail", WatchSourceDetailHandler),
    
    # 瞭望采集
    (r"/admin/watch", WatchHandler),
    (r"/admin/watch/collect", WatchCollectHandler),
    (r"/admin/watch/results", WatchResultsHandler),

    # 模型引擎
    (r"/admin/model-engine", ModelEngineHandler),
    (r"/admin/model-engine/detail", ModelEngineDetailHandler),
    (r"/admin/model-engine/sse", ModelEngineSSEHandler),
    (r"/admin/model-engine/stats", ModelEngineStatsHandler),

    # 数据仓库
    (r"/admin/data-warehouse", DataWarehouseHandler),
    (r"/admin/data-warehouse/detail", DataWarehouseDetailHandler),
    (r"/admin/data-warehouse/sse", DataWarehouseSSEHandler),

    # 数字员工
    (r"/admin/digital-employee", DigitalEmployeeHandler),
    (r"/admin/digital-employee/detail", DigitalEmployeeDetailHandler),
    (r"/admin/digital-employee/crud", DigitalEmployeeCRUDHandler),
    (r"/admin/digital-employee/upload", DigitalEmployeeUploadHandler),
    (r"/admin/digital-employee/sse-test", DigitalEmployeeSSETestHandler),

    # AI 对话（用户侧/管理员均可访问）
    (r"/chat", UserChatHandler),
    (r"/chat/conversation", ChatConversationHandler),
    (r"/chat/sse", ChatSSEHandler),
], **settings)

if __name__ == "__main__":
    app.listen(10011)
    print("Server started at http://localhost:10011")
    tornado.ioloop.IOLoop.current().start()
