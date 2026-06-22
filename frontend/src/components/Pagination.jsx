// NOT BUILT LOCALLY - see frontend/README.md
export default function Pagination({ page, pages, total, onPage }) {
  if (pages <= 1) return <p className="muted small">{total} result{total === 1 ? "" : "s"}</p>;
  return (
    <nav className="pagination" aria-label="Pages">
      <button type="button" disabled={page <= 1} onClick={() => onPage(page - 1)}>Previous</button>
      <span>Page {page} of {pages} ({total})</span>
      <button type="button" disabled={page >= pages} onClick={() => onPage(page + 1)}>Next</button>
    </nav>
  );
}
