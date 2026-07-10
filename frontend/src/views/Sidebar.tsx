
const NAV_ITEMS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'recording', label: '1) Start/Stop Recording' },
  { id: 'audio', label: '2) Audio Devices' },
  { id: 'language', label: '3) Language Selection' },
  { id: 'scripts', label: '4) Run Scripts' },
  { id: 'tests', label: '5) Run Tests' },
  { id: 'events', label: 'Events (Live SSE)' },
];

type SidebarProps = {
  activePage: string;
  onNavigate: (pageId: string) => void;
  onToggleVisibility: () => void;
};

export default function Sidebar({ activePage, onNavigate, onToggleVisibility }: SidebarProps) {
  return (
    <aside className="sidebar card">
      <div className="sidebar-header">
        <h2>Navigation</h2>
        <button type="button" onClick={onToggleVisibility} className="sidebar-toggle-btn">
          Hide
        </button>
      </div>
      <nav className="sidebar-nav">
        {NAV_ITEMS.map((item) => (
          <button
            key={item.id}
            type="button"
            className={`sidebar-link ${activePage === item.id ? 'active' : ''}`}
            onClick={() => onNavigate(item.id)}
          >
            {item.label}
          </button>
        ))}
      </nav>
    </aside>
  );
}


