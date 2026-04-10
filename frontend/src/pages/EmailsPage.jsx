import { useEffect, useState } from 'react'

export default function EmailsPage() {
  const [emails, setEmails] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('/api/v1/emails/')
      .then((r) => r.json())
      .then((data) => setEmails(data))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <p>Loading...</p>

  return (
    <div>
      <h1>Emails</h1>
      {emails.length === 0 && <p>No emails yet.</p>}
      <ul>
        {emails.map((e) => (
          <li key={e.id}>
            <strong>{e.subject}</strong> — {e.sender}
            <br />
            <small>{new Date(e.received_at).toLocaleString()}</small>
          </li>
        ))}
      </ul>
    </div>
  )
}
