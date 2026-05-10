const API_BASE = '/api';

function getToken() {
  return localStorage.getItem('access_token');
}

function headers(includeAuth = true) {
  const h = { 'Content-Type': 'application/json' };
  if (includeAuth) {
    const t = getToken();
    if (t) h['Authorization'] = `Bearer ${t}`;
  }
  return h;
}

function handle401() {
  localStorage.removeItem('access_token');
  window.dispatchEvent(new CustomEvent('auth:unauthorized'));
}

export async function register(username, email, password, options = {}) {
  const body = { username, email, password }
  if (options.age != null && options.age !== '') body.age = options.age
  if (options.gender != null && options.gender !== '') body.gender = options.gender
  const res = await fetch(`${API_BASE}/auth/register`, {
    method: 'POST',
    headers: headers(false),
    body: JSON.stringify(body),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Registration failed');
  return data;
}

export async function login(email, password) {
  const res = await fetch(`${API_BASE}/auth/login`, {
    method: 'POST',
    headers: headers(false),
    body: JSON.stringify({ email, password }),
  });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || 'Login failed');
  return data;
}

export async function verifyToken() {
  const res = await fetch(`${API_BASE}/auth/verify`, { headers: headers() });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Token invalid or expired');
  return data;
}

export async function getMe() {
  const res = await fetch(`${API_BASE}/auth/me`, { headers: headers() });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Unauthorized');
  return data;
}

export async function updateProfile(payload) {
  const res = await fetch(`${API_BASE}/auth/profile`, {
    method: 'PATCH',
    headers: headers(),
    body: JSON.stringify(payload),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to update profile');
  return data;
}

export async function logout() {
  try {
    await fetch(`${API_BASE}/auth/logout`, {
      method: 'POST',
      headers: headers(),
    });
  } finally {
    handle401();
  }
}

export async function getUsers(q = '', options = {}) {
  const url = q ? `${API_BASE}/users?q=${encodeURIComponent(q)}` : `${API_BASE}/users`;
  const res = await fetch(url, { headers: headers(), signal: options.signal });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to fetch users');
  return data.users;
}

export async function getConversations() {
  const res = await fetch(`${API_BASE}/conversations`, { headers: headers() });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to fetch conversations');
  return data.conversations;
}

export async function createConversation({ type, participant_ids, name, image_url }) {
  const res = await fetch(`${API_BASE}/conversations`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({
      type,
      participant_ids: participant_ids || [],
      name: name || '',
      image_url: image_url || undefined,
    }),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to create conversation');
  return data;
}

export async function leaveConversation(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/leave`, {
    method: 'POST',
    headers: headers(),
  });
  if (res.status === 401) handle401();
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || 'Failed to leave group');
  }
}

export async function getConversation(id) {
  const res = await fetch(`${API_BASE}/conversations/${id}`, { headers: headers() });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to fetch conversation');
  return data;
}

export async function getMessages(conversationId, limit = 50) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages?limit=${limit}`, { headers: headers() });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to fetch messages');
  return { messages: data.messages || [], readBy: data.read_by || {}, myLastReadMessageId: data.my_last_read_message_id };
}

export async function sendMessage(conversationId, content) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ content }),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to send message');
  return data;
}

export async function getSmartReplies(conversationId, text) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages/smart-replies`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify(text ? { text } : {}),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to get suggestions');
  return data.suggestions;
}

export async function chatAssistant(conversationId, message) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/assistant`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ message }),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Assistant failed');
  return data.reply;
}

export async function getSummary(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/summarize`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({}),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to summarize');
  return data.summary;
}

export async function markRead(conversationId, lastReadMessageId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/read`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ last_read_message_id: lastReadMessageId }),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to mark read');
  return data;
}

export async function addReaction(conversationId, messageId, emoji = '👍') {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages/${messageId}/reactions`, {
    method: 'POST',
    headers: headers(),
    body: JSON.stringify({ emoji }),
  });
  const data = await res.json().catch(() => ({}));
  if (res.status === 401) handle401();
  if (!res.ok) throw new Error(data.error || 'Failed to add reaction');
  return data;
}

export async function removeReaction(conversationId, messageId, emoji = '👍') {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages/${messageId}/reactions?emoji=${encodeURIComponent(emoji)}`, {
    method: 'DELETE',
    headers: headers(),
  });
  if (res.status === 401) handle401();
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || 'Failed to remove reaction');
  }
}

export async function deleteMessage(conversationId, messageId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}/messages/${messageId}`, {
    method: 'DELETE',
    headers: headers(),
  });
  if (res.status === 401) handle401();
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || 'Failed to delete message');
  }
}

export async function deleteConversation(conversationId) {
  const res = await fetch(`${API_BASE}/conversations/${conversationId}`, {
    method: 'DELETE',
    headers: headers(),
  });
  if (res.status === 401) handle401();
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.error || 'Failed to delete conversation');
  }
}
