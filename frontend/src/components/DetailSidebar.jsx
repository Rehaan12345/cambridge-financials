import { formatCurrency } from "../lib/format";

function DonorSidebar({ detail }) {
  return (
    <>
      <p className="sidebar-kicker">Donor</p>
      <h2>{detail.contributor}</h2>
      <p className="sidebar-summary">
        {formatCurrency(detail.total_amount)} across {detail.contribution_count} contribution
        {detail.contribution_count === 1 ? "" : "s"}
      </p>
      <p className="sidebar-meta">{detail.date_label}</p>
      <ul className="detail-list">
        {detail.contributions.map((contribution, index) => (
          <li key={`${detail.id}-${index}`} className="detail-item">
            <div className="detail-topline">
              <strong>{formatCurrency(contribution.amount)}</strong>
              <span>{contribution.date}</span>
            </div>
            <div className="detail-line">Employer: {contribution.employer}</div>
            <div className="detail-line">Recipient: {contribution.recipient}</div>
          </li>
        ))}
      </ul>
    </>
  );
}

function EmployerSidebar({ detail }) {
  return (
    <>
      <p className="sidebar-kicker">Employer</p>
      <h2>{detail.name}</h2>
      <p className="sidebar-summary">
        {detail.donor_count} donating employee{detail.donor_count === 1 ? "" : "s"}
      </p>
      <p className="sidebar-meta">{formatCurrency(detail.total_amount)} in mapped donations</p>
      <ul className="detail-list">
        {detail.contributions.map((contribution, index) => (
          <li key={`${detail.id}-${index}`} className="detail-item">
            <div className="detail-topline">
              <strong>{contribution.contributor}</strong>
              <span>{formatCurrency(contribution.amount)}</span>
            </div>
            <div className="detail-line">Recipient: {contribution.recipient}</div>
            <div className="detail-line">Date: {contribution.date}</div>
          </li>
        ))}
      </ul>
    </>
  );
}

export function DetailSidebar({ selection, data, onClose }) {
  if (!selection) {
    return (
      <aside className="detail-sidebar empty">
        <p className="sidebar-kicker">Explore</p>
        <h2>Click a bubble</h2>
        <p className="sidebar-summary">
          Select a donor to see where and when they gave, or select an employer to see employees
          connected to that workplace.
        </p>
      </aside>
    );
  }

  const detail =
    selection.type === "donor"
      ? data.donor_details?.[selection.id]
      : data.employer_details?.[selection.id];

  if (!detail) {
    return (
      <aside className="detail-sidebar empty">
        <button className="sidebar-close" onClick={onClose} type="button">
          Close
        </button>
        <p className="sidebar-summary">No detail is available for this selection.</p>
      </aside>
    );
  }

  return (
    <aside className="detail-sidebar">
      <button className="sidebar-close" onClick={onClose} type="button">
        Close
      </button>
      {selection.type === "donor" ? <DonorSidebar detail={detail} /> : <EmployerSidebar detail={detail} />}
    </aside>
  );
}
