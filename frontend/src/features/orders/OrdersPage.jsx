import Icon from "../../shared/components/Icon.jsx";
import { formatMoney } from "../../shared/utils/format.js";

export default function OrdersPage({ orders, loading }) {
  return <section className="data-view"><div className="data-view-heading"><div><div className="eyebrow">THE DETAILS</div><h1>Orders</h1><p>Every thoughtful purchase, all in one place.</p></div><span className="summary-pill">{orders.length} total</span></div>
    {loading ? <div className="loading-state">Finding your orders…</div> : orders.length === 0 ? <div className="empty-state"><div className="empty-icon"><Icon name="box" size={24} /></div><h3>No orders just yet</h3><p>When someone finds their new favorite thing, it will show up here.</p></div> :
      <div className="table-card"><table><thead><tr><th>ORDER</th><th>CUSTOMER</th><th>ITEMS</th><th>PAYMENT</th><th>STATUS</th><th>TOTAL</th></tr></thead><tbody>{orders.map((order) => <tr key={order.id}><td><strong className="order-id">{order.id}</strong><small>{new Date(order.created_at).toLocaleString()}</small></td><td>{order.customer_name}<small>{order.customer_email}</small></td><td>{order.items.reduce((sum, item) => sum + item.quantity, 0)} items</td><td><span className="status-dot" />{order.payment_status}</td><td><span className="status-badge">{order.status}</span></td><td className="amount">{formatMoney(order.total_cents)}</td></tr>)}</tbody></table></div>}
  </section>;
}
