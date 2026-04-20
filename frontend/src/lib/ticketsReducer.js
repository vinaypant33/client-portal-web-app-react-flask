// State for the ticket list page: filters, sort, pagination and the fetched page.
// A filter or sort change always goes back to page 1.

export const initialListState = {
  filters: { status: [], priority: [], q: "", assignee: "" },
  sort: "-updated_at",
  page: 1,
  perPage: 20,
  data: null,
  loading: false,
  error: null,
};

export function ticketsReducer(state, action) {
  switch (action.type) {
    case "filter":
      return { ...state, filters: { ...state.filters, [action.name]: action.value }, page: 1 };
    case "toggle": {
      const current = state.filters[action.name];
      const next = current.includes(action.value) ? current.filter((v) => v !== action.value) : [...current, action.value];
      return { ...state, filters: { ...state.filters, [action.name]: next }, page: 1 };
    }
    case "sort":
      // clicking the active column flips direction
      return { ...state, sort: state.sort === action.column ? `-${action.column}` : action.column, page: 1 };
    case "page":
      return { ...state, page: Math.max(1, Math.min(action.page, state.data ? state.data.pages : action.page)) };
    case "loading":
      return { ...state, loading: true, error: null };
    case "loaded":
      return { ...state, loading: false, data: action.data };
    case "failed":
      return { ...state, loading: false, error: action.error };
    case "reset":
      return { ...initialListState, perPage: state.perPage };
    default:
      throw new Error(`unknown action ${action.type}`);
  }
}

export function toApiQuery(state) {
  return { ...state.filters, sort: state.sort, page: state.page, per_page: state.perPage };
}
