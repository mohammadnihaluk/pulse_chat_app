import { useState, useEffect, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import { getConversations, createConversation, deleteConversation, leaveConversation } from '../api/client'
import ConversationList from '../components/ConversationList'
import ChatView from '../components/ChatView'
import UserList from '../components/UserList'
import './ChatPage.css'

export default function ChatPage() {
  const { user } = useAuth()
  const [conversations, setConversations] = useState([])
  const [current, setCurrent] = useState(null)
  const [chatTitle, setChatTitle] = useState('Chat')
  const [showUserList, setShowUserList] = useState(false)
  const [userListGroupMode, setUserListGroupMode] = useState(false)
  const [deleteConvConfirm, setDeleteConvConfirm] = useState(false)
  const [leaveGroupConfirm, setLeaveGroupConfirm] = useState(false)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const loadConversations = useCallback(() => {
    getConversations()
      .then(setConversations)
      .catch((err) => setError(err.message))
      .finally(() => setLoading(false))
  }, [])

  useEffect(() => {
    loadConversations()
  }, [loadConversations])

  function handleSelectConversation(conv) {
    setCurrent(conv)
  }

  async function handleSelectUser(selectedUser) {
    setShowUserList(false)
    try {
      const conv = await createConversation({
        type: 'direct',
        participant_ids: [selectedUser.id],
      })
      setConversations((prev) => {
        const exists = prev.some((c) => c.id === conv.id)
        return exists ? prev : [conv, ...prev]
      })
      setCurrent(conv)
    } catch (err) {
      setError(err.message)
      loadConversations()
    }
  }

  function handleStartGroup() {
    setUserListGroupMode(true)
    setShowUserList(true)
  }

  async function handleCreateGroup({ participant_ids, name, image_url }) {
    setShowUserList(false)
    setUserListGroupMode(false)
    try {
      const conv = await createConversation({ type: 'group', participant_ids, name, image_url })
      setConversations((prev) => {
        const exists = prev.some((c) => c.id === conv.id)
        return exists ? prev : [conv, ...prev]
      })
      setCurrent(conv)
    } catch (err) {
      setError(err.message)
      loadConversations()
    }
  }

  function confirmLeaveGroup() {
    setLeaveGroupConfirm(true)
  }

  function cancelLeaveGroup() {
    setLeaveGroupConfirm(false)
  }

  async function doLeaveGroup() {
    if (!current?.id || current?.type !== 'group') return
    try {
      await leaveConversation(current.id)
      setConversations((prev) => prev.filter((c) => c.id !== current.id))
      setCurrent(null)
      setChatTitle('Chat')
    } catch (err) {
      setError(err.message)
    }
    setLeaveGroupConfirm(false)
  }

  function confirmDeleteConversation() {
    setDeleteConvConfirm(true)
  }

  function cancelDeleteConversation() {
    setDeleteConvConfirm(false)
  }

  async function doDeleteConversation() {
    if (!current?.id) return
    try {
      await deleteConversation(current.id)
      setConversations((prev) => prev.filter((c) => c.id !== current.id))
      setCurrent(null)
      setChatTitle('Chat')
    } catch (err) {
      setError(err.message)
    }
    setDeleteConvConfirm(false)
  }

  return (
    <div className="chat-page">
      <aside className="chat-sidebar">
        <div className="sidebar-header">
          <div className="sidebar-brand">
            <span className="material-icons">chat</span>
            <span>Chat</span>
          </div>
          <div className="sidebar-actions">
            <button
              type="button"
              className="icon-btn"
              onClick={() => { setUserListGroupMode(false); setShowUserList(true); }}
              title="New chat"
            >
              <span className="material-icons">edit_note</span>
            </button>
          </div>
        </div>
        <div className="sidebar-user">
          {user?.avatar_url ? (
            <img src={user.avatar_url} alt="" className="sidebar-user-avatar" />
          ) : (
            <span className="material-icons">person</span>
          )}
          <span className="sidebar-username">{user?.username}</span>
        </div>
        <ConversationList
          conversations={conversations}
          currentId={current?.id}
          currentUserId={user?.id}
          onSelect={handleSelectConversation}
        />
      </aside>

      <main className="chat-main">
        <header className="chat-header">
          <h1 className="chat-title">{chatTitle}</h1>
          <div className="chat-header-actions">
            {current?.type === 'group' && (
              <button
                type="button"
                className="leave-group-btn"
                onClick={confirmLeaveGroup}
                title="Leave group"
              >
                <span className="material-icons">exit_to_app</span>
                Leave group
              </button>
            )}
            {current && (
              <button
                type="button"
                className="delete-chat-btn"
                onClick={confirmDeleteConversation}
                title="Delete conversation"
              >
                <span className="material-icons">delete_outline</span>
              </button>
            )}
          </div>
        </header>
        {error && (
          <div className="chat-page-error">
            {error}
            <button type="button" onClick={() => setError('')}>Dismiss</button>
          </div>
        )}
        <ChatView
          conversation={current}
          onConversationTitle={setChatTitle}
        />
      </main>

      {showUserList && (
        <UserList
          onSelectUser={handleSelectUser}
          onStartGroup={handleStartGroup}
          onClose={() => { setShowUserList(false); setUserListGroupMode(false); }}
          groupMode={userListGroupMode}
          onCreateGroup={handleCreateGroup}
        />
      )}

      {leaveGroupConfirm && (
        <div className="chat-modal-overlay" onClick={cancelLeaveGroup}>
          <div className="chat-modal" onClick={(e) => e.stopPropagation()}>
            <div className="chat-modal-header">
              <h3>Leave group?</h3>
            </div>
            <div className="chat-modal-body">
              <p>You will no longer see this group or its messages. Others will stay in the group.</p>
              <div className="chat-modal-actions">
                <button type="button" className="btn-secondary" onClick={cancelLeaveGroup}>Cancel</button>
                <button type="button" className="btn-danger" onClick={doLeaveGroup}>Leave group</button>
              </div>
            </div>
          </div>
        </div>
      )}
      {deleteConvConfirm && (
        <div className="chat-modal-overlay" onClick={cancelDeleteConversation}>
          <div className="chat-modal" onClick={(e) => e.stopPropagation()}>
            <div className="chat-modal-header">
              <h3>Delete entire conversation?</h3>
            </div>
            <div className="chat-modal-body">
              <p>All messages will be permanently deleted. This cannot be undone.</p>
              <div className="chat-modal-actions">
                <button type="button" className="btn-secondary" onClick={cancelDeleteConversation}>Cancel</button>
                <button type="button" className="btn-danger" onClick={doDeleteConversation}>Delete conversation</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
