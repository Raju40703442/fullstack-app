function Metric({ label, value, note, accent }) {
  return <div className="metric-card"><span>{label}</span><strong className={accent ? "metric-accent" : ""}>{value}</strong><small>{note}</small></div>;
}

export default function InventoryPage({ inventory, loading }) {
  return <section className="data-view"><div className="data-view-heading"><div><div className="eyebrow">BACK OF HOUSE</div><h1>Inventory</h1><p>A clear view of what's on the shelf.</p></div></div>
    <div className="metric-grid"><Metric label="Available units" value={inventory.total_units} note="Across all products" /><Metric label="Products to watch" value={inventory.low_stock_count} note="10 units or fewer" accent={inventory.low_stock_count > 0} /><Metric label="Products listed" value={inventory.items.length} note="In the current collection" /></div>
    {loading ? <div className="loading-state">Counting the good things…</div> : <div className="table-card"><table><thead><tr><th>PRODUCT</th><th>CATEGORY</th><th>AVAILABLE</th><th>RESERVED</th><th>STOCK LEVEL</th></tr></thead><tbody>{inventory.items.map((item) => <tr key={item.product_id}><td><strong>{item.name}</strong><small>{item.product_id}</small></td><td>{item.category}</td><td><strong>{item.quantity} units</strong></td><td>{item.reserved}</td><td><span className={`stock-level ${item.quantity <= 5 ? "critical" : item.quantity <= 10 ? "low" : "in-stock"}`}><i />{item.quantity <= 5 ? "Running low" : item.quantity <= 10 ? "Low stock" : "In stock"}</span></td></tr>)}</tbody></table></div>}
  </section>;
}
