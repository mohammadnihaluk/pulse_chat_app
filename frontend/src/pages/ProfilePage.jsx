import { useState, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { updateProfile } from '../api/client'
import { AVATAR_URLS, GENDER_OPTIONS } from '../data/avatars'
import './Profile.css'

export default function ProfilePage() {
  const { user, refreshUser } = useAuth()
  const [username, setUsername] = useState('')
  const [email, setEmail] = useState('')
  const [age, setAge] = useState('')
  const [gender, setGender] = useState('')
  const [avatarUrl, setAvatarUrl] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [success, setSuccess] = useState(false)

  useEffect(() => {
    if (user) {
      setUsername(user.username || '')
      setEmail(user.email || '')
      setAge(user.age != null ? String(user.age) : '')
      setGender(user.gender || '')
      setAvatarUrl(user.avatar_url || '')
    }
  }, [user])

  async function handleSubmit(e) {
    e.preventDefault()
    setError('')
    setSuccess(false)
    setSaving(true)
    try {
      const payload = {
        age: age.trim() === '' ? null : parseInt(age, 10),
        gender: gender || null,
        avatar_url: avatarUrl || null,
      }
      const updated = await updateProfile(payload)
      refreshUser(updated)
      setSuccess(true)
    } catch (err) {
      setError(err.message || 'Failed to update profile')
    } finally {
      setSaving(false)
    }
  }

  const currentAvatarUrl = avatarUrl || AVATAR_URLS[0]

  return (
    <div className="profile-page">
      <div className="profile-card">
        <div className="profile-header">
          <Link to="/" className="profile-back">
            <span className="material-icons">arrow_back</span>
            Back to Chat
          </Link>
          <h1>Profile</h1>
          <p className="profile-subtitle">You can update age, gender, and avatar. Username and email cannot be changed.</p>
        </div>

        <div className="profile-avatar-section">
          <div className="profile-avatar-preview">
            <img src={currentAvatarUrl} alt="Avatar" />
          </div>
          <p className="profile-avatar-label">Choose an avatar</p>
          <div className="profile-avatar-grid">
            {AVATAR_URLS.map((url) => (
              <button
                key={url}
                type="button"
                className={`profile-avatar-option ${avatarUrl === url ? 'selected' : ''}`}
                onClick={() => setAvatarUrl(url)}
                title="Select avatar"
              >
                <img src={url} alt="" />
              </button>
            ))}
          </div>
        </div>

        <form className="profile-form" onSubmit={handleSubmit}>
          {error && <div className="profile-error">{error}</div>}
          {success && <div className="profile-success">Profile updated.</div>}

          <label className="profile-readonly">
            <span className="profile-label">Username</span>
            <input type="text" value={username} readOnly disabled placeholder="Username" />
          </label>

          <label className="profile-readonly">
            <span className="profile-label">Email</span>
            <input type="text" value={email} readOnly disabled placeholder="Email" />
            <span className="profile-email-note">Username and email cannot be changed.</span>
          </label>

          <label>
            <span className="profile-label">Age</span>
            <input
              type="number"
              min="1"
              max="120"
              value={age}
              onChange={(e) => setAge(e.target.value)}
              placeholder="Age (optional)"
            />
          </label>

          <label>
            <span className="profile-label">Gender</span>
            <select value={gender} onChange={(e) => setGender(e.target.value)}>
              {GENDER_OPTIONS.map((opt) => (
                <option key={opt.value || 'none'} value={opt.value}>
                  {opt.label}
                </option>
              ))}
            </select>
          </label>

          <button type="submit" className="profile-submit" disabled={saving}>
            {saving ? 'Saving…' : 'Save changes'}
          </button>
        </form>
      </div>
    </div>
  )
}
