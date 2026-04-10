import { BrowserRouter, Routes, Route, Link } from 'react-router-dom'
import EmailsPage from './pages/EmailsPage'
import ProcessesPage from './pages/ProcessesPage'

export default function App() {
  return (
    <BrowserRouter>
      <nav style={{ padding: '1rem', borderBottom: '1px solid #ccc', display: 'flex', gap: '1rem' }}>
        <Link to="/">Emails</Link>
        <Link to="/processes">Processes</Link>
      </nav>
      <main style={{ padding: '1rem' }}>
        <Routes>
          <Route path="/" element={<EmailsPage />} />
          <Route path="/processes" element={<ProcessesPage />} />
        </Routes>
      </main>
    </BrowserRouter>
  )
}
