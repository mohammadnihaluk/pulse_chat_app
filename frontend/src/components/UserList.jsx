import { useState, useEffect } from 'react'
import { getUsers } from '../api/client'
import { AVATAR_URLS } from '../data/avatars'
import './UserList.css'

const SEARCH_DEBOUNCE_MS = 350
const GROUP_IMAGE_OPTIONS = AVATAR_URLS.slice(0, 16)

export default function UserList({ onSelectUser, onStartGroup, onClose, groupMode = false, onCreateGroup }) {
  const [users, setUsers] = useState([])
  const [search, setSearch] = useState('')
  const [debouncedSearch, setDebouncedSearch] = useState('')
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [selectedIds, setSelectedIds] = useState([])
  const [groupName, setGroupName] = useState('')
  const [groupImageUrl, setGroupImageUrl] = useState('')

  useEffect(() => {
    const t = setTimeout(() => setDebouncedSearch(search), SEARCH_DEBOUNCE_MS)
    return () => clearTimeout(t)
  }, [search])

  useEffect(() => {
    const ac = new AbortController()
    let cancelled = false
    setLoading(true)
    setError('')
    getUsers(debouncedSearch, { signal: ac.signal })
      .then((data) => { if (!cancelled) setUsers(data || []) })
      .catch((err) => {
        if (cancelled || err.name === 'AbortError') return
        setError(err.message || 'Failed to load users')
      })
      .finally(() => { if (!cancelled) setLoading(false) })
    return () => {
      cancelled = true
      ac.abort()
    }
  }, [debouncedSearch])

  function toggleUser(id) {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  function handleCreateGroup() {
    if (selectedIds.length === 0) {
      setError('Select at least one member')
      return
    }
    onCreateGroup?.({
      participant_ids: selectedIds,
      name: groupName.trim() || 'Group Chat',
      image_url: groupImageUrl || undefined,
    })
    onClose()
  }

  return (
    <div className="user-list-overlay" onClick={onClose}>
      <div className="user-list-modal" onClick={(e) => e.stopPropagation()}>
        <div className="user-list-header">
          <h2>{groupMode ? 'New group' : 'New chat'}</h2>
          <button type="button" className="icon-btn" onClick={onClose} aria-label="Close">
            <span className="material-icons">close</span>
          </button>
        </div>
        {!groupMode && (
          <div className="user-list-actions">
            <button type="button" className="user-list-action" onClick={onStartGroup}>
              <span className="material-icons">group_add</span>
              New group
            </button>
          </div>
        )}
        {groupMode && (
          <>
            <div className="user-list-group-name">
              <span className="material-icons">label</span>
              <input
                type="text"
                placeholder="Group name"
                value={groupName}
                onChange={(e) => setGroupName(e.target.value)}
              />
            </div>
            <div className="user-list-group-image">
              <span className="material-icons">image</span>
              <span className="user-list-group-image-label">Group image</span>
              <div className="user-list-group-image-grid">
                {GROUP_IMAGE_OPTIONS.map((url) => (
                  <button
                    key={url}
                    type="button"
                    className={`user-list-group-image-option ${groupImageUrl === url ? 'selected' : ''}`}
                    onClick={() => setGroupImageUrl(url)}
                    title="Select group image"
                  >
                    <img src={url} alt="" />
                  </button>
                ))}
              </div>
            </div>
          </>
        )}
        <div className="user-list-search">
          <span className="material-icons">search</span>
          <input
            type="text"
            placeholder="Search users..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            autoFocus={!groupMode}
          />
        </div>
        <div className="user-list-body">
          {error && <div className="user-list-error">{error}</div>}
          {loading ? (
            <div className="user-list-loading">
              <span className="material-icons spin">refresh</span>
              Loading…
            </div>
          ) : users.length === 0 ? (
            <div className="user-list-empty">No users found</div>
          ) : (
            users.map((u) => (
              <button
                key={u.id}
                type="button"
                className={`user-list-item ${groupMode ? 'selectable' : ''} ${selectedIds.includes(u.id) ? 'selected' : ''}`}
                onClick={() => (groupMode ? toggleUser(u.id) : onSelectUser(u))}
              >
                {groupMode && (
                  <span className="user-list-check">
                    <span className="material-icons">
                      {selectedIds.includes(u.id) ? 'check_circle' : 'radio_button_unchecked'}
                    </span>
                  </span>
                )}
                <span className="user-list-avatar">
                  {u.avatar_url ? (
                    <img src={u.avatar_url} alt="" />
                  ) : (
                    <span className="material-icons">person</span>
                  )}
                </span>
                <div className="user-list-details">
                  <span className="user-list-name">{u.username}</span>
                  <span className="user-list-email">{u.email}</span>
                </div>
                {!groupMode && <span className="material-icons">chevron_right</span>}
              </button>
            ))
          )}
        </div>
        {groupMode && (
          <div className="user-list-footer">
            <button type="button" className="user-list-create-group" onClick={handleCreateGroup}>
              <span className="material-icons">group_add</span>
              Create group {selectedIds.length > 0 && `(${selectedIds.length})`}
            </button>
          </div>
        )}
      </div>
    </div>
  )
}
