import { useEffect, useState } from 'react'

export default function ProcessesPage() {
  const [processes, setProcesses] = useState([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetch('/api/v1/processes/')
      .then((r) => r.json())
      .then((data) => setProcesses(data))
      .finally(() => setLoading(false))
  }, [])

  async function toggle(name, enabled) {
    const res = await fetch(`/api/v1/processes/${name}`, {
      method: 'PATCH',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ enabled }),
    })
    if (res.ok) {
      const updated = await res.json()
      setProcesses((prev) => prev.map((p) => (p.name === name ? updated : p)))
    }
  }

  if (loading) return <p>Loading...</p>

  return (
    <div>
      <h1>Processes</h1>
      <table>
        <thead>
          <tr>
            <th style={{ textAlign: 'left', paddingRight: '2rem' }}>Process</th>
            <th>Enabled</th>
          </tr>
        </thead>
        <tbody>
          {processes.map((p) => (
            <tr key={p.id}>
              <td style={{ paddingRight: '2rem' }}>{p.name}</td>
              <td>
                <input
                  type="checkbox"
                  checked={p.enabled}
                  onChange={(e) => toggle(p.name, e.target.checked)}
                />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}
