export default function ComparisonTable({ rows }) {
  if (!Array.isArray(rows) || rows.length === 0) return null;

  const attributeKeys = Array.from(
    new Set(rows.flatMap((row) => Object.keys(row).filter((k) => k !== "Product")))
  );

  const highlightKeys = new Set(["Price (₹)", "Value score", "Rating", "In stock"]);

  return (
    <div className="comparison-wrap" role="region" aria-label="Product comparison table">
      <table className="comparison-table">
        <thead>
          <tr>
            <th className="comparison-table__sticky">Attribute</th>
            {rows.map((row, idx) => (
              <th key={row.Product || idx}>{row.Product || `Product ${idx + 1}`}</th>
            ))}
          </tr>
        </thead>
        <tbody>
          {attributeKeys.map((attr) => (
            <tr key={attr} className={highlightKeys.has(attr) ? "comparison-table__row--highlight" : ""}>
              <th scope="row" className="comparison-table__sticky">
                {attr}
              </th>
              {rows.map((row, idx) => {
                const value = row[attr];
                return <td key={idx}>{value !== undefined && value !== null ? String(value) : "—"}</td>;
              })}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
