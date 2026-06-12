import { useState, useRef, useEffect, useCallback } from 'react'
import ChatContainer from './components/ChatContainer'
import SessionSidebar from './components/SessionSidebar'
import KnowledgeBasePanel from './components/KnowledgeBasePanel'
import SettingsModal from './components/SettingsModal'

export interface Message {
  role: 'user' | 'assistant'
  content: string
  timestamp: string
}

export interface Session {
  id: string
  title: string
  created_at: string
  updated_at: string
  message_count: number
}

const API_BASE = '/api'

function App() {
  const [sessions, setSessions] = useState<Session[]>([])
  const [activeSession, setActiveSession] = useState<string>('default')
  const [messages, setMessages] = useState<Message[]>([])
  const [showKBPanel, setShowKBPanel] = useState(false)
  const [showSettings, setShowSettings] = useState(false)
  const [streaming, setStreaming] = useState(false)
  const [intent, setIntent] = useState('')
  const [error, setError] = useState('')

  // 加载会话列表
  const loadSessions = useCallback(async () => {
    try {
      const res = await fetch(`${API_BASE}/session/list`)
      if (res.ok) {
        const data = await res.json()
        setSessions(data)
      }
    } catch (e) {
      console.error('加载会话列表失败', e)
    }
  }, [])

  // 加载会话消息
  const loadMessages = useCallback(async (sessionId: string) => {
    try {
      const res = await fetch(`${API_BASE}/session/${sessionId}/messages`)
      if (res.ok) {
        const data = await res.json()
        setMessages(data)
      }
    } catch (e) {
      console.error('加载消息失败', e)
    }
  }, [])

  useEffect(() => {
    loadSessions()
  }, [loadSessions])

  useEffect(() => {
    loadMessages(activeSession)
  }, [activeSession, loadMessages])

  // 创建新会话
  const createSession = async () => {
    try {
      const res = await fetch(`${API_BASE}/session/create`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title: '新对话' }),
      })
      if (res.ok) {
        const data = await res.json()
        setActiveSession(data.id)
        setMessages([])
        loadSessions()
      }
    } catch (e) {
      console.error('创建会话失败', e)
    }
  }

  // 删除会话
  const deleteSession = async (sessionId: string) => {
    try {
      await fetch(`${API_BASE}/session/${sessionId}`, { method: 'DELETE' })
      if (activeSession === sessionId) {
        setActiveSession('default')
        setMessages([])
      }
      loadSessions()
    } catch (e) {
      console.error('删除会话失败', e)
    }
  }

  // 发送消息（SSE 流式）
  const sendMessage = async (question: string) => {
    if (!question.trim() || streaming) return

    setError('')
    setStreaming(true)
    setIntent('')

    // 添加用户消息
    const userMsg: Message = {
      role: 'user',
      content: question,
      timestamp: new Date().toISOString(),
    }
    setMessages(prev => [...prev, userMsg])

    // 添加空的 AI 消息占位
    const aiMsg: Message = {
      role: 'assistant',
      content: '',
      timestamp: new Date().toISOString(),
    }
    setMessages(prev => [...prev, aiMsg])

    try {
      const res = await fetch(`${API_BASE}/chat/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question,
          session_id: activeSession,
          stream: true,
        }),
      })

      const reader = res.body?.getReader()
      if (!reader) return

      const decoder = new TextDecoder()
      let buffer = ''

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        buffer += decoder.decode(value, { stream: true })
        const lines = buffer.split('\n')
        buffer = lines.pop() || ''

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data = JSON.parse(line.slice(6))
              if (data.type === 'intent') {
                setIntent(data.content)
              } else if (data.type === 'token') {
                setMessages(prev => {
                  const updated = [...prev]
                  const last = updated[updated.length - 1]
                  if (last.role === 'assistant') {
                    updated[updated.length - 1] = {
                      ...last,
                      content: last.content + data.content,
                    }
                  }
                  return updated
                })
              } else if (data.type === 'error') {
                setError(data.content)
              } else if (data.type === 'done') {
                // 完成
              }
            } catch { /* ignore parse errors */ }
          }
        }
      }
    } catch (e: any) {
      setError(e.message || '请求失败')
      setMessages(prev => {
        const updated = [...prev]
        const last = updated[updated.length - 1]
        if (last.role === 'assistant' && !last.content) {
          updated[updated.length - 1] = {
            ...last,
            content: '抱歉，请求失败，请重试。',
          }
        }
        return updated
      })
    } finally {
      setStreaming(false)
      loadSessions()
    }
  }

  return (
    <div className="app">
      <SessionSidebar
        sessions={sessions}
        activeSession={activeSession}
        onSelect={setActiveSession}
        onCreate={createSession}
        onDelete={deleteSession}
      />

      <div className="main-area">
        <header className="top-bar">
          <h1 className="logo">智能客服</h1>
          <div className="top-actions">
            <button
              className={`icon-btn ${showKBPanel ? 'active' : ''}`}
              onClick={() => setShowKBPanel(!showKBPanel)}
              title="知识库管理"
            >
              📚 知识库
            </button>
            <button
              className="icon-btn"
              onClick={() => setShowSettings(true)}
              title="设置"
            >
              ⚙️ 设置
            </button>
          </div>
        </header>

        <div className="content-wrapper">
          {showKBPanel && (
            <KnowledgeBasePanel onClose={() => setShowKBPanel(false)} />
          )}

          <ChatContainer
            messages={messages}
            streaming={streaming}
            intent={intent}
            error={error}
            onSend={sendMessage}
          />
        </div>
      </div>

      {showSettings && (
        <SettingsModal onClose={() => setShowSettings(false)} />
      )}
    </div>
  )
}

export default App