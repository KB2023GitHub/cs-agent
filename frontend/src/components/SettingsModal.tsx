import { useState, useEffect } from 'react'

interface SettingsInfo {
  model_name: string
  temperature: number
  provider: string
}

interface Props {
  onClose: () => void
}

export default function SettingsModal({ onClose }: Props) {
  const [settings, setSettings] = useState<SettingsInfo>({
    model_name: '',
    temperature: 0.7,
    provider: 'qwen',
  })
  const [saved, setSaved] = useState(false)

  useEffect(() => {
    const load = async () => {
      try {
        const res = await fetch('/api/settings')
        if (res.ok) {
          const data = await res.json()
          setSettings(data)
        }
      } catch (e) {
        console.error('加载设置失败', e)
      }
    }
    load()
  }, [])

  const handleSave = async () => {
    try {
      const res = await fetch('/api/settings', {
        method: 'PUT',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      })
      if (res.ok) {
        setSaved(true)
        setTimeout(() => setSaved(false), 2000)
      }
    } catch (e) {
      console.error('保存设置失败', e)
    }
  }

  return (
    <div className="modal-overlay" onClick={onClose}>
      <div className="modal" onClick={(e) => e.stopPropagation()}>
        <h2>系统设置</h2>

        <div className="form-group">
          <label>模型名称</label>
          <input
            type="text"
            value={settings.model_name}
            onChange={(e) => setSettings({ ...settings, model_name: e.target.value })}
            placeholder="如: qwen-turbo, qwen3.5-plus"
          />
        </div>

        <div className="form-group">
          <label>温度 (Temperature)</label>
          <input
            type="number"
            step="0.1"
            min="0"
            max="2"
            value={settings.temperature}
            onChange={(e) => setSettings({ ...settings, temperature: parseFloat(e.target.value) })}
          />
        </div>

        <div className="form-group">
          <label>提供商</label>
          <input
            type="text"
            value={settings.provider}
            disabled
          />
        </div>

        <div className="modal-actions">
          {saved && <span style={{ color: '#16a34a', fontSize: '13px', marginRight: 'auto' }}>已保存</span>}
          <button className="btn-secondary" onClick={onClose}>取消</button>
          <button className="btn-primary" onClick={handleSave}>保存</button>
        </div>
      </div>
    </div>
  )
}