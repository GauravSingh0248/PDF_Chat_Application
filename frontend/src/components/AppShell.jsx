import { NavLink, useNavigate } from "react-router-dom";

function AppShell({
  children,
  title,
  subtitle,
  actions = null,
  showNav = true,
}) {
  const navigate = useNavigate();

  return (
    <div className="app-shell">
      <header className="app-topbar">
        <div className="app-topbar-left">
          <button
            type="button"
            className="brand"
            onClick={() => navigate("/")}
            aria-label="Go to home"
          >
            Academic Document <span>Intelligence</span>
          </button>

          {showNav && (
            <nav className="app-nav" aria-label="Primary">
              <NavLink to="/documents" className="app-nav-link">
                Documents
              </NavLink>
              <NavLink to="/chats/archived" className="app-nav-link">
                Archived chats
              </NavLink>
              <NavLink to="/pyq" className="app-nav-link">
                PYQ Analysis
              </NavLink>
            </nav>
          )}
        </div>

        {actions && <div className="app-topbar-actions">{actions}</div>}
      </header>

      {(title || subtitle) && (
        <div className="app-page-header">
          <div>
            {title && <h1>{title}</h1>}
            {subtitle && <p>{subtitle}</p>}
          </div>
        </div>
      )}

      <div className={title || subtitle ? "app-content" : "app-content-flush"}>
        {children}
      </div>
    </div>
  );
}

export default AppShell;
