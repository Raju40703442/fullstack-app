from services.orders.api.routes import router
from services.orders.db.bootstrap import initialize
from services.shared.core.app import create_service_app

app = create_service_app("ShopEasy Orders Service", router, initialize)
