from services.inventory.api.routes import router
from services.inventory.db.bootstrap import initialize
from services.shared.core.app import create_service_app

app = create_service_app("ShopEasy Inventory Service", router, initialize)
