import { useCallback, useEffect, useMemo, useState } from "react";
import CheckoutDrawer from "../features/checkout/CheckoutDrawer.jsx";
import CatalogPage from "../features/catalog/CatalogPage.jsx";
import InventoryPage from "../features/inventory/InventoryPage.jsx";
import OrdersPage from "../features/orders/OrdersPage.jsx";
import PaymentsPage from "../features/payments/PaymentsPage.jsx";
import { fetchStoreData, placeOrder } from "../shared/api/storeApi.js";
import StoreLayout from "./StoreLayout.jsx";

function App() {
  const [view, setView] = useState("Catalog");
  const [products, setProducts] = useState([]);
  const [orders, setOrders] = useState([]);
  const [payments, setPayments] = useState([]);
  const [inventory, setInventory] = useState({ items: [], total_units: 0, low_stock_count: 0 });
  const [cart, setCart] = useState({});
  const [category, setCategory] = useState("All");
  const [query, setQuery] = useState("");
  const [checkoutOpen, setCheckoutOpen] = useState(false);
  const [customer, setCustomer] = useState({ name: "", email: "", payment: "card" });
  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const loadData = useCallback(async () => {
    setError("");
    try {
      const storeData = await fetchStoreData();
      setProducts(storeData.products);
      setOrders(storeData.orders);
      setPayments(storeData.payments);
      setInventory(storeData.inventory);
    } catch (issue) {
      setError(issue.message);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { loadData(); }, [loadData]);

  const visibleProducts = useMemo(() => products.filter((product) => {
    const matchesCategory = category === "All" || product.category === category;
    const matchesQuery = `${product.name} ${product.description} ${product.category}`.toLowerCase().includes(query.toLowerCase());
    return matchesCategory && matchesQuery;
  }), [products, category, query]);
  const cartItems = useMemo(() => products.filter((product) => cart[product.id]).map((product) => ({ ...product, quantity: cart[product.id] })), [products, cart]);
  const cartCount = cartItems.reduce((sum, item) => sum + item.quantity, 0);
  const cartTotal = cartItems.reduce((sum, item) => sum + item.price_cents * item.quantity, 0);

  function changeQuantity(product, delta) {
    setCart((current) => {
      const next = { ...current };
      const quantity = (next[product.id] || 0) + delta;
      if (quantity <= 0) delete next[product.id];
      else if (quantity <= product.stock) next[product.id] = quantity;
      return next;
    });
  }

  async function submitOrder(event) {
    event.preventDefault();
    setBusy(true);
    setError("");
    try {
      const order = await placeOrder({
        customer_name: customer.name,
        customer_email: customer.email,
        payment_method: customer.payment,
        items: cartItems.map(({ id, quantity }) => ({ product_id: id, quantity })),
      });
      setCart({});
      setCheckoutOpen(false);
      setCustomer({ name: "", email: "", payment: "card" });
      setSuccess(`Order ${order.id} is confirmed. Your order is on its way.`);
      setView("Orders");
      await loadData();
    } catch (issue) {
      setError(issue.message);
    } finally {
      setBusy(false);
    }
  }

  return (
    <>
      <StoreLayout
        view={view}
        onNavigate={setView}
        onOpenCart={() => setCheckoutOpen(true)}
        cartCount={cartCount}
        orderCount={orders.length}
        onRefresh={loadData}
        error={error}
        success={success}
        onDismissError={() => setError("")}
        onDismissSuccess={() => setSuccess("")}
      >
        {view === "Catalog" && <CatalogPage products={visibleProducts} category={category} setCategory={setCategory} query={query} setQuery={setQuery} onAdd={changeQuantity} cart={cart} loading={loading} />}
        {view === "Orders" && <OrdersPage orders={orders} loading={loading} />}
        {view === "Inventory" && <InventoryPage inventory={inventory} loading={loading} />}
        {view === "Payments" && <PaymentsPage payments={payments} loading={loading} />}
      </StoreLayout>
      {checkoutOpen && (
        <CheckoutDrawer
          items={cartItems}
          total={cartTotal}
          customer={customer}
          busy={busy}
          onCustomerChange={setCustomer}
          onQuantityChange={changeQuantity}
          onClose={() => setCheckoutOpen(false)}
          onSubmit={submitOrder}
        />
      )}
    </>
  );
}

export default App;
