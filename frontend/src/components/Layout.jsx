import { Link, useLocation } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import './Layout.css'

export default function Layout({ children }) {
  const { user, logout } = useAuth()
  const location = useLocation()

  return (
    <div className="app-layout">
      <header className="app-navbar">
        <div className="navbar-inner">
          <Link to="/" className="navbar-brand">
            <span className="material-icons">chat_bubble_outline</span>
            <span>PulseChat</span>
          </Link>
          <nav className="navbar-links">
            <Link
              to="/"
              className={`navbar-link ${location.pathname === '/' ? 'active' : ''}`}
            >
              <span className="material-icons">forum</span>
              Messages
            </Link>
            <Link
              to="/profile"
              className={`navbar-link ${location.pathname === '/profile' ? 'active' : ''}`}
            >
              <span className="material-icons">person_outline</span>
              Profile
            </Link>
          </nav>
          <div className="navbar-right">
            {user?.avatar_url ? (
              <img src={user.avatar_url} alt="" className="navbar-avatar" />
            ) : (
              <span className="material-icons navbar-avatar-placeholder">person</span>
            )}
            <span className="navbar-username">{user?.username}</span>
            <button type="button" className="navbar-logout" onClick={logout} title="Log out">
              <span className="material-icons">logout</span>
              Log out
            </button>
          </div>
        </div>
      </header>

      <main className="app-main">
        {children}
      </main>

      <footer className="app-footer">
        <div className="footer-inner">
          <div className="footer-brand">
            <span className="material-icons">chat_bubble_outline</span>
            <span>Real-Time Chat with PulseChat</span>
          </div>
          <div className="footer-links">
            <Link to="/">Messages</Link>
            <Link to="/profile">Profile</Link>
          </div>
          <p className="footer-copy">
            © {new Date().getFullYear()} Chat Application. Built with React &amp; Flask.
          </p>
        </div>
      </footer>
    </div>
  )
}
