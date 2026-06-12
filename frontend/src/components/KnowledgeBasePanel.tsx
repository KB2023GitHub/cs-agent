import { useState, useEffect } from 'react'

interface KBInfo {
  name: string
  document_count: number
  status: string
}

interface Props {
  onClose: () => void
}

export default function KnowledgeBasePanel({ onClose }: Props) {
  const [kbList, setKbList] = useState<KBInfo[]>([])
  const [files, setFiles] = useState<FileList | null>(null)
  const [uploading, setUploading] = useState(false)
  const [status, setStatus] = useState('')

  const loadKBList = async () => {
    try {
      const res = await fetch('/api/kb/list')
      if (res.ok) {
        const data = await res.json()
        setKbList(data)
      }
    } catch (e) {
      console.error('加载知识库列表失败', e)
    }
  }

  useEffect(() => {
    loadKBList()
  }, [])

  const handleUpload = async () => {
    if (!files || files.length === 0) return
    setUploading(true)
    setStatus('正在上传并构建索引...')

    const formData = new FormData()
    for (let i = 0; i < files.length; i++) {
      formData.append('files', files[i])
    }

    try {
      const res = await fetch('/api/kb/upload', {
        method: 'POST',
        body: formData,
      })
      if (res.ok) {
        const data = await res.json()
        setStatus(`上传成功！文档: ${data.document_count}, 分块: ${data.chunk_count}`)
        setFiles(null)
        loadKBList()
      } else {
        const err = await res.json()
        setStatus(`上传失败: ${err.detail}`)
      }
    } catch (e: any) {
      setStatus(`上传失败: ${e.message}`)
    } finally {
      setUploading(false)
    }
  }

  const handleActivate = async (name: string) => {
    try {
      await fetch('/api/kb/activate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })
      loadKBList()
    } catch (e) {
      console.error('激活知识库失败', e)
    }
  }

  return (
    <div className="kb-panel">
      <div className="kb-header">
        <h3>知识库管理</h3>
        <button className="close-btn" onClick={onClose}>×</button>
      </div>

      <div className="upload-area">
        <input
          type="file"
          className="file-input"
          multiple
          accept=".pdf,.md,.txt,.docx"
          onChange={(e) => setFiles(e.target.files)}
        />
        <button
          className="upload-btn"
          onClick={handleUpload}
          disabled={!files || files.length === 0 || uploading}
        >
          {uploading ? '上传中...' : '上传并构建索引'}
        </button>
        {status && <div className="upload-status">{status}</div>}
      </div>

      <div className="kb-list">
        <h4 style={{ fontSize: '13px', color: '#64748b', marginBottom: '8px' }}>知识库列表</h4>
        {kbList.map(kb => (
          <div
            key={kb.name}
            className={`kb-item ${kb.status === 'active' ? 'active' : ''}`}
            onClick={() => handleActivate(kb.name)}
          >
            <span>{kb.name}</span>
            <span className="kb-status">
              {kb.document_count} 文档 · {kb.status === 'active' ? '激活' : '未激活'}
            </span>
          </div>
        ))}
        {kbList.length === 0 && (
          <div style={{ fontSize: '13px', color: '#94a3b8', padding: '8px' }}>
            暂无知识库，请上传文档
          </div>
        )}
      </div>
    </div>
  )
}