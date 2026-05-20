import { formatCurrency } from "../lib/format";

export function HoverCard({ contributor, date, amount }) {
  return (
    <div className="hover-card">
      <strong>{contributor}</strong>
      <span>{date}</span>
      <span>{formatCurrency(amount)}</span>
    </div>
  );
}
