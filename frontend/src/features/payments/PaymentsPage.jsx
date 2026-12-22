import Icon from "../../shared/components/Icon.jsx";
import { formatMoney } from "../../shared/utils/format.js";

export default function PaymentsPage({ payments, loading }) {
  return <section className="data-view"><div className="data-view-heading"><div><div className="eyebrow">MONEY, WELL HANDLED</div><h1>Payments</h1><p>Payment activity from across your store.</p></div><span className="summary-pill">{payments.length} transactions</span></div>
    {loading ? <div className="loading-state">Gathering payment activity…</div> : payments.length === 0 ? <div className="empty-state"><div className="empty-icon"><Icon name="card" size={24} /></div><h3>No payments yet</h3><p>Payment activity will appear after your first order.</p></div> :
      <div className="table-card"><table><thead><tr><th>TRANSACTION</th><th>ORDER</th><th>CUSTOMER</th><th>METHOD</th><th>STATUS</th><th>AMOUNT</th></tr></thead><tbody>{payments.map((payment) => <tr key={payment.id}><td><strong className="order-id">{payment.id}</strong><small>{new Date(payment.created_at).toLocaleString()}</small></td><td>{payment.order_id}</td><td>{payment.customer_name}</td><td className="capitalize">{payment.method.replaceAll("_", " ")}</td><td><span className={`status-badge ${payment.status === "pending" ? "pending" : ""}`}>{payment.status}</span></td><td className="amount">{formatMoney(payment.amount_cents)}</td></tr>)}</tbody></table></div>}
  </section>;
}
