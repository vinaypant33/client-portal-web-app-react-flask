// NOT BUILT LOCALLY - see frontend/README.md
// Generic sortable table. columns: [{key, label, sortable, render(row)}]

export default function DataTable({ columns, rows, sort, onSort, onRowClick, empty = "Nothing here yet." }) {
  if (!rows.length) return <p className="muted pad">{empty}</p>;
  const active = sort ? sort.replace(/^-/, "") : null;
  const arrow = sort && sort.startsWith("-") ? "\u25BC" : "\u25B2";
  return (
    <table className="table">
      <thead>
        <tr>
          {columns.map((c) => (
            <th key={c.key} aria-sort={active === c.key ? (sort.startsWith("-") ? "descending" : "ascending") : "none"}>
              {c.sortable ? (
                <button type="button" className="link" onClick={() => onSort(c.key)}>
                  {c.label} {active === c.key ? arrow : ""}
                </button>
              ) : c.label}
            </th>
          ))}
        </tr>
      </thead>
      <tbody>
        {rows.map((row) => (
          <tr key={row.id} onClick={onRowClick ? () => onRowClick(row) : undefined} className={onRowClick ? "clickable" : ""}>
            {columns.map((c) => <td key={c.key}>{c.render ? c.render(row) : row[c.key]}</td>)}
          </tr>
        ))}
      </tbody>
    </table>
  );
}
