import { Session } from '../App'

interface Props {
  sessions: Session[]
  activeSession: string
  onSelect: (id: string) => void
  onCreate: () => void
  onDelete: (id: string) => void
}

export default function SessionSidebar({ sessions, activeSession, onSelect, onCreate, onDelete }: Props) {
  return (
    <div className="sidebar">
      <div className="sidebar-header">
        <button className="new-chat-btn" onClick={onCreate}>
          + 新对话
        </button>
      </div>

      <div className="session-list">
        {sessions.map(session => (
          <div
            key={session.id}
            className={`session-item ${session.id === activeSession ? 'active' : ''}`}
            onClick={() => onSelect(session.id)}
          >
            <span className="session-title">{session.title}</span>
            <button
              className="session-delete"
              onClick={(e) => {
                e.stopPropagation()
                onDelete(session.id)
              }}
            >
              ×
            </button>
          </div>
        ))}
        {sessions.length === 0 && (
          <div style={{ padding: '16px', fontSize: '13px', color: '#94a3b8', textAlign: 'center' }}>
            暂无对话记录
          </div>
        )}
      </div>
    </div>
  )
}