import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'
import { Message } from '../App'

interface Props {
  messages: Message[]
  streaming: boolean
  intent: string
  error: string
  onSend: (question: string) => void
}

export default function ChatContainer({ messages, streaming, intent, error, onSend }: Props) {
  const [input, setInput] = useState('')
  const messagesEndRef = useRef<HTMLDivElement>(null)
  const textareaRef = useRef<HTMLTextAreaElement>(null)

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSend = () => {
    if (!input.trim() || streaming) return
    onSend(input.trim())
    setInput('')
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
    }
  }

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      handleSend()
    }
  }

  const handleInput = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value)
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto'
      textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 120) + 'px'
    }
  }

  return (
    <div className="chat-container">
      <div className="chat-messages">
        {messages.length === 0 && (
          <div className="empty-chat">
            <h2>智能客服助手</h2>
            <p>您好！我是智能客服小助手，有什么可以帮您的？</p>
          </div>
        )}

        {intent && (
          <div className="intent-badge">
            {intent === 'knowledge' ? '📖 知识问答' : intent === 'chitchat' ? '💬 闲聊' : intent === 'complaint' ? '🚨 投诉' : ''}
          </div>
        )}

        {messages.map((msg, i) => (
          <div key={i} className={`message-bubble ${msg.role}`}>
            <div className="bubble-content">
              {msg.role === 'assistant' ? (
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {msg.content || (streaming && i === messages.length - 1 ? '思考中...' : '')}
                </ReactMarkdown>
              ) : (
                msg.content
              )}
            </div>
            <div className="bubble-time">
              {new Date(msg.timestamp).toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit' })}
            </div>
          </div>
        ))}

        <div ref={messagesEndRef} />
      </div>

      {error && <div className="error-banner">{error}</div>}

      <div className="chat-input-area">
        <div className="input-wrapper">
          <textarea
            ref={textareaRef}
            className="chat-input"
            rows={1}
            placeholder="输入您的问题..."
            value={input}
            onChange={handleInput}
            onKeyDown={handleKeyDown}
            disabled={streaming}
          />
          <button
            className="send-btn"
            onClick={handleSend}
            disabled={!input.trim() || streaming}
          >
            {streaming ? '发送中...' : '发送'}
          </button>
        </div>
      </div>
    </div>
  )
}