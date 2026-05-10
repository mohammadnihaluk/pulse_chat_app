import './ConversationList.css'

export default function ConversationList({ conversations, currentId, currentUserId, onSelect }) {
  function otherParticipant(conv) {
    return (conv.participants || []).find((p) => p.user && p.user.id !== currentUserId)
  }

  function displayName(conv) {
    if (conv.type === 'group' && conv.name) return conv.name
    const other = otherParticipant(conv)
    return other ? other.user?.username || other.user?.email || 'Unknown' : 'Chat'
  }

  return (
    <div className="conversation-list">
      {conversations.length === 0 ? (
        <div className="conversation-list-empty">
          <span className="material-icons">forum</span>
          <p>No conversations yet</p>
          <span>Start a new chat above</span>
        </div>
      ) : (
        conversations.map((conv) => {
          const other = otherParticipant(conv)
          const avatarUrl = conv.type === 'direct' && other?.user?.avatar_url ? other.user.avatar_url : null
          return (
            <button
              key={conv.id}
              type="button"
              className={`conversation-item ${conv.id === currentId ? 'active' : ''}`}
              onClick={() => onSelect(conv)}
            >
              <span className="conversation-avatar">
                {conv.type === 'group' ? (
                  conv.image_url ? (
                    <img src={conv.image_url} alt="" />
                  ) : (
                    <span className="material-icons">group</span>
                  )
                ) : avatarUrl ? (
                  <img src={avatarUrl} alt="" />
                ) : (
                  <span className="material-icons">person</span>
                )}
              </span>
              <div className="conversation-info">
                <span className="conversation-name">{displayName(conv)}</span>
                <span className="conversation-meta">
                  {conv.type === 'group' ? 'Group' : 'Direct'}
                </span>
              </div>
            </button>
          )
        })
      )}
    </div>
  )
}
