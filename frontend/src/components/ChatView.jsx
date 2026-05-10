import { useState, useEffect, useRef, useCallback } from 'react'
import { useAuth } from '../context/AuthContext'
import {
  getMessages,
  sendMessage as apiSendMessage,
  getSmartReplies,
  getSummary,
  deleteMessage as apiDeleteMessage,
  markRead,
  addReaction,
  removeReaction,
} from '../api/client'
import { useSocket, useSocketOn } from '../hooks/useSocket'
import './ChatView.css'

export default function ChatView({ conversation, onConversationTitle }) {
  const { user } = useAuth()
  const [messages, setMessages] = useState([])
  const [input, setInput] = useState('')
  const [suggestions, setSuggestions] = useState([])
  const [loadingSuggestions, setLoadingSuggestions] = useState(false)
  const [sending, setSending] = useState(false)
  const [summary, setSummary] = useState(null)
  const [loadingSummary, setLoadingSummary] = useState(false)
  const [summaryError, setSummaryError] = useState('')
  const [deleteConfirm, setDeleteConfirm] = useState(null)
  const [typingUser, setTypingUser] = useState(null)
  const [readBy, setReadBy] = useState({})
  const typingTimeoutRef = useRef(null)
  const messagesEndRef = useRef(null)
  const { socket, connected } = useSocket()

  const convId = conversation?.id
  const token = typeof localStorage !== 'undefined' ? localStorage.getItem('access_token') : null

  const scrollToBottom = useCallback(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [])

  useEffect(() => {
    if (!convId) return
    getMessages(convId)
      .then(({ messages: list, readBy: rb }) => {
        setMessages(list || [])
        setReadBy(rb || {})
        if (list?.length) markRead(convId, list[list.length - 1].id).catch(() => {})
      })
      .catch(() => setMessages([]))
  }, [convId])

  useEffect(() => {
    scrollToBottom()
  }, [messages, scrollToBottom])

  useSocketOn(
    socket,
    'new_message',
    useCallback(
      (msg) => {
        if (msg.conversation_id === convId) {
          setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]))
          if (msg.sender_id !== user?.id) markRead(convId, msg.id).catch(() => {})
        }
      },
      [convId, user?.id]
    )
  )

  useSocketOn(
    socket,
    'message_deleted',
    useCallback(
      (data) => {
        if (data.conversation_id === convId && data.message_id) {
          setMessages((prev) => prev.filter((m) => m.id !== data.message_id))
        }
      },
      [convId]
    )
  )

  useSocketOn(
    socket,
    'user_typing',
    useCallback(
      (data) => {
        if (data.conversation_id === convId) setTypingUser({ id: data.user_id, username: data.username })
      },
      [convId]
    )
  )

  useSocketOn(
    socket,
    'user_stopped_typing',
    useCallback(
      (data) => {
        if (data.conversation_id === convId) {
          setTypingUser((prev) => (prev?.id === data.user_id ? null : prev))
        }
      },
      [convId]
    )
  )

  useSocketOn(
    socket,
    'read_receipt',
    useCallback(
      (data) => {
        if (data.conversation_id === convId && data.user_id !== user?.id) {
          setReadBy((prev) => ({ ...prev, [data.user_id]: data.last_read_message_id }))
        }
      },
      [convId, user?.id]
    )
  )

  useSocketOn(
    socket,
    'reaction_added',
    useCallback(
      (data) => {
        if (data.conversation_id === convId && data.message) {
          setMessages((prev) => prev.map((m) => (m.id === data.message_id ? data.message : m)))
        }
      },
      [convId]
    )
  )

  useSocketOn(
    socket,
    'reaction_removed',
    useCallback(
      (data) => {
        if (data.conversation_id === convId && data.message) {
          setMessages((prev) => prev.map((m) => (m.id === data.message_id ? data.message : m)))
        }
      },
      [convId]
    )
  )

  useEffect(() => {
    if (!socket || !connected || !convId || !token) return
    socket.emit('join_conversation', { conversation_id: convId, access_token: token })
    return () => {
      socket.emit('leave_conversation', { conversation_id: convId })
    }
  }, [socket, connected, convId, token])

  useEffect(() => {
    if (!conversation) return
    const other = (conversation.participants || []).find((p) => p.user && p.user.id !== user?.id)
    const title =
      conversation.type === 'group' && conversation.name
        ? conversation.name
        : other
          ? other.user?.username || other.user?.email || 'Chat'
          : 'Chat'
    onConversationTitle(title)
  }, [conversation, user?.id, onConversationTitle])

  function emitTypingStart() {
    if (socket && connected && convId && token) {
      socket.emit('typing_start', { conversation_id: convId, access_token: token })
    }
  }

  function emitTypingStop() {
    if (socket && connected && convId && token) {
      socket.emit('typing_stop', { conversation_id: convId, access_token: token })
    }
  }

  function handleInputChange(e) {
    const v = e.target.value
    setInput(v)
    if (typingTimeoutRef.current) clearTimeout(typingTimeoutRef.current)
    if (v.trim()) {
      emitTypingStart()
      typingTimeoutRef.current = setTimeout(() => {
        emitTypingStop()
        typingTimeoutRef.current = null
      }, 2000)
    } else {
      emitTypingStop()
    }
  }

  async function handleSend(e) {
    e.preventDefault()
    const text = input.trim()
    if (!text || !convId || sending) return
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current)
      typingTimeoutRef.current = null
    }
    emitTypingStop()
    setSending(true)
    setInput('')
    setSuggestions([])
    try {
      const msg = await apiSendMessage(convId, text)
      setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]))
    } catch (err) {
      setInput(text)
    } finally {
      setSending(false)
    }
  }

  async function handleReaction(msg, emoji) {
    if (!convId) return
    const hasReaction = (msg.reactions || []).some((r) => r.emoji === emoji && (r.user_ids || []).includes(user?.id))
    try {
      if (hasReaction) await removeReaction(convId, msg.id, emoji)
      else await addReaction(convId, msg.id, emoji)
    } catch {
      // ignore
    }
  }

  async function loadSuggestions() {
    if (!convId || loadingSuggestions) return
    setLoadingSuggestions(true)
    try {
      const lastMsg = messages.length > 0 ? messages[messages.length - 1] : null
      const textToReplyTo =
        lastMsg && lastMsg.sender_id !== user?.id ? lastMsg.content : input.trim() || null
      const list = await getSmartReplies(convId, textToReplyTo)
      setSuggestions(list || [])
    } catch {
      setSuggestions([])
    } finally {
      setLoadingSuggestions(false)
    }
  }

  async function sendSuggestionAsMessage(text) {
    const trimmed = (text || '').trim()
    if (!trimmed || !convId || sending) return
    if (typingTimeoutRef.current) {
      clearTimeout(typingTimeoutRef.current)
      typingTimeoutRef.current = null
    }
    emitTypingStop()
    setSending(true)
    setSuggestions([])
    try {
      const msg = await apiSendMessage(convId, trimmed)
      setMessages((prev) => (prev.some((m) => m.id === msg.id) ? prev : [...prev, msg]))
    } finally {
      setSending(false)
    }
  }

  async function loadSummary() {
    if (!convId || loadingSummary) return
    setLoadingSummary(true)
    setSummaryError('')
    setSummary(null)
    try {
      const s = await getSummary(convId)
      setSummary(s)
    } catch (e) {
      setSummaryError(e.message || 'Failed to summarize')
    } finally {
      setLoadingSummary(false)
    }
  }

  function closeSummaryModal() {
    setSummary(null)
    setSummaryError('')
  }

  function confirmDeleteMessage(msg) {
    setDeleteConfirm({ type: 'message', message: msg })
  }

  function confirmDeleteMessageDone() {
    setDeleteConfirm(null)
  }

  async function doDeleteMessage() {
    if (!deleteConfirm || deleteConfirm.type !== 'message' || !convId) return
    const { message } = deleteConfirm
    try {
      await apiDeleteMessage(convId, message.id)
      setMessages((prev) => prev.filter((m) => m.id !== message.id))
    } catch (err) {
      setSummaryError(err.message)
    }
    setDeleteConfirm(null)
  }

  if (!conversation) {
    return (
      <div className="chat-view chat-view-empty">
        <span className="material-icons">forum</span>
        <p>Select a conversation or start a new chat</p>
      </div>
    )
  }

  return (
    <div className="chat-view">
      <div className="chat-messages">
        {messages.map((msg) => (
          <div
            key={msg.id}
            className={`chat-message ${msg.sender_id === user?.id ? 'own' : ''}`}
          >
            <div className="chat-message-bubble">
              <div className="chat-message-head">
                {msg.sender_id !== user?.id && (
                  <span className="chat-message-sender">{msg.sender?.username}</span>
                )}
                {msg.sender_id === user?.id && (
                  <button
                    type="button"
                    className="chat-message-delete"
                    onClick={() => confirmDeleteMessage(msg)}
                    title="Delete message"
                  >
                    <span className="material-icons">delete_outline</span>
                  </button>
                )}
              </div>
              <p className="chat-message-text">{msg.content}</p>
              <div className="chat-message-meta">
                <span className="chat-message-time">
                  {msg.created_at
                    ? new Date(msg.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
                    : ''}
                </span>
                {msg.sender_id === user?.id && (() => {
                  const maxRead = Math.max(0, ...Object.values(readBy))
                  const isRead = maxRead > 0 && msg.id <= maxRead
                  return (
                    <span className="chat-message-read" title={isRead ? 'Read' : 'Sent'}>
                      <span className="material-icons">{isRead ? 'done_all' : 'done'}</span>
                    </span>
                  )
                })()}
                {msg.category && (
                  <span className={`chat-message-tag ${msg.category === 'toxic' ? 'toxic' : ''}`}>
                    {msg.category}
                  </span>
                )}
              </div>
              {(msg.reactions || []).length > 0 && (
                <div className="chat-message-reactions">
                  {(msg.reactions || []).map((r) => (
                    <button
                      key={r.emoji}
                      type="button"
                      className={`chat-reaction-chip ${(r.user_ids || []).includes(user?.id) ? 'own' : ''}`}
                      onClick={() => handleReaction(msg, r.emoji)}
                      title={`${r.count} ${r.emoji}`}
                    >
                      <span>{r.emoji}</span>
                      {r.count > 1 && <span className="chat-reaction-count">{r.count}</span>}
                    </button>
                  ))}
                </div>
              )}
              <div className="chat-message-reaction-bar">
                {['👍', '❤️', '😂', '🎉', '🔥', '👏'].map((emoji) => (
                  <button
                    key={emoji}
                    type="button"
                    className="chat-reaction-btn"
                    onClick={() => handleReaction(msg, emoji)}
                    title={`React ${emoji}`}
                  >
                    {emoji}
                  </button>
                ))}
              </div>
            </div>
          </div>
        ))}
        {typingUser && (
          <div className="chat-typing-indicator">
            <span className="chat-typing-dots animate-typing-bounce">...</span>
            <span>{typingUser.username} is typing</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      <div className="chat-suggestions-bar">
        <button
          type="button"
          className="suggestions-trigger"
          onClick={loadSuggestions}
          disabled={loadingSuggestions}
        >
          <span className="material-icons">lightbulb</span>
          {loadingSuggestions ? 'Loading…' : 'Smart replies'}
        </button>
        <button
          type="button"
          className="suggestions-trigger"
          onClick={loadSummary}
          disabled={loadingSummary}
        >
          <span className="material-icons">summarize</span>
          {loadingSummary ? 'Summarizing…' : 'Summarize chat'}
        </button>
        {suggestions.length > 0 && (
          <div className="suggestions-list">
            {suggestions.map((s, i) => (
              <button
                key={i}
                type="button"
                className="suggestion-chip"
                onClick={() => sendSuggestionAsMessage(s)}
                disabled={sending}
              >
                {s}
              </button>
            ))}
          </div>
        )}
      </div>

      <form className="chat-input-form" onSubmit={handleSend}>
        <input
          type="text"
          className="chat-input"
          placeholder="Type a message..."
          value={input}
          onChange={handleInputChange}
          disabled={sending}
        />
        <button
          type="submit"
          className="chat-send"
          disabled={sending || !input.trim()}
        >
          <span className="material-icons">send</span>
        </button>
      </form>

      {summary !== null && (
        <div className="chat-modal-overlay" onClick={closeSummaryModal}>
          <div className="chat-modal" onClick={(e) => e.stopPropagation()}>
            <div className="chat-modal-header">
              <h3>Chat summary</h3>
              <button type="button" className="icon-btn" onClick={closeSummaryModal}>
                <span className="material-icons">close</span>
              </button>
            </div>
            <div className="chat-modal-body">
              {summaryError ? (
                <p className="chat-modal-error">{summaryError}</p>
              ) : (
                <div className="chat-summary-content">
                  {(summary || '')
                    .split(/\n\n+/)
                    .filter(Boolean)
                    .map((paragraph, i) => (
                      <p key={i}>{paragraph}</p>
                    ))}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {deleteConfirm?.type === 'message' && (
        <div className="chat-modal-overlay confirm-modal" onClick={confirmDeleteMessageDone}>
          <div className="chat-modal" onClick={(e) => e.stopPropagation()}>
            <div className="chat-modal-header">
              <h3>Delete message?</h3>
            </div>
            <div className="chat-modal-body">
              <p>This message will be removed for everyone. This cannot be undone.</p>
              <div className="chat-modal-actions">
                <button type="button" className="btn-secondary" onClick={confirmDeleteMessageDone}>Cancel</button>
                <button type="button" className="btn-danger" onClick={doDeleteMessage}>Delete</button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
