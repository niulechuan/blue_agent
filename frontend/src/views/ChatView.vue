<script setup>
import { ref, nextTick, onMounted, watch, inject } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import axios from 'axios'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { API_BASE } from '../config'

const route = useRoute()
const router = useRouter()
const refreshConversations = inject('refreshConversations')

const messages = ref([])
const inputMessage = ref('')
const isLoading = ref(false)
const isUploading = ref(false)
const chatContainer = ref(null)
const fileInput = ref(null)
const uploadedFiles = ref([])

let abortController = null
let pollingInterval = null

const scrollToBottom = async () => {
  await nextTick()
  if (chatContainer.value) {
    chatContainer.value.scrollTop = chatContainer.value.scrollHeight
  }
}

const fetchHistory = async (convId) => {
  try {
    const res = await axios.get(`${API_BASE}/conversations/${convId}/messages`)
    messages.value = res.data.map(m => ({
      role: m.role,
      content: m.content
    }))
    scrollToBottom()
  } catch (err) {
    console.error('Failed to fetch history', err)
  }
}

const checkActiveTasks = async (convId) => {
  try {
    const res = await axios.get(`${API_BASE}/conversations/${convId}/tasks/active`)
    if (res.data && res.data.length > 0) {
      startPolling(res.data[0].id)
    }
  } catch (err) {
    console.error('Failed to check active tasks', err)
  }
}

const initChat = async () => {
  const convId = route.query.id
  if (convId) {
    await fetchHistory(convId)
    await checkActiveTasks(convId)
  } else {
    messages.value = [
      {
        role: 'assistant',
        content: '你好！我是你的智能助理。我已经加载了你配置的所有技能，现在我们可以开始对话了，或者你可以去左侧的技能编辑器中为我定义新的能力。'
      }
    ]
  }
}

onMounted(() => {
  initChat()
})

watch(() => route.query.id, () => {
  // If navigating to a new chat, stop any ongoing polling from previous chat
  if (pollingInterval) {
    clearInterval(pollingInterval)
    pollingInterval = null
    isLoading.value = false
  }
  initChat()
})

const startPolling = (taskId) => {
  const startTime = Date.now()
  isLoading.value = true
  
  pollingInterval = setInterval(async () => {
    if (Date.now() - startTime > 360000) {
      clearInterval(pollingInterval)
      pollingInterval = null
      messages.value.push({ role: 'assistant', content: '请求超时（超过6分钟）。' })
      isLoading.value = false
      scrollToBottom()
      return
    }
    
    try {
      const statusRes = await axios.get(`${API_BASE}/tasks/${taskId}`)
      const statusData = statusRes.data
      
      if (statusData.status === 'completed') {
        clearInterval(pollingInterval)
        pollingInterval = null
        
        messages.value.push({
          role: statusData.result.role,
          content: statusData.result.content
        })
        
        if (!route.query.id && statusData.result.conversation_id) {
          router.replace({ query: { id: statusData.result.conversation_id } })
          if (refreshConversations) refreshConversations()
        }
        
        isLoading.value = false
        scrollToBottom()
      } else if (statusData.status === 'error') {
        clearInterval(pollingInterval)
        pollingInterval = null
        messages.value.push({
          role: 'assistant',
          content: `系统错误: ${statusData.result.error || '未知错误'}`
        })
        isLoading.value = false
        scrollToBottom()
      }
    } catch (pollErr) {
      console.error('Polling error', pollErr)
    }
  }, 3000)
}

const handleEnter = (e) => {
  if (e.isComposing) return
  sendMessage()
}

const stopGeneration = () => {
  if (abortController) {
    abortController.abort()
    abortController = null
  }
  if (pollingInterval) {
    clearInterval(pollingInterval)
    pollingInterval = null
  }
  isLoading.value = false
}

const triggerFileUpload = () => {
  if (fileInput.value) {
    fileInput.value.click()
  }
}

const handleFileUpload = async (e) => {
  const file = e.target.files[0]
  if (!file) return
  
  isUploading.value = true
  const formData = new FormData()
  formData.append('file', file)
  
  try {
    const res = await axios.post(`${API_BASE}/upload`, formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    })
    uploadedFiles.value.push(res.data)
  } catch (err) {
    console.error('Upload failed', err)
    alert('文件上传失败，请检查后端服务。')
  } finally {
    isUploading.value = false
    e.target.value = '' // reset
  }
}

const removeFile = (index) => {
  uploadedFiles.value.splice(index, 1)
}

const sendMessage = async () => {
  const text = inputMessage.value.trim()
  // if no text but there are files, we still allow sending
  if ((!text && uploadedFiles.value.length === 0) || isLoading.value) return
  
  // Construct the actual message sent to the backend
  let finalMessage = text
  if (uploadedFiles.value.length > 0) {
    const fileContexts = uploadedFiles.value.map(f => `[User Uploaded File: ${f.local_path} (URL: ${f.url})]`).join('\n')
    finalMessage = `${fileContexts}\n\n${text}`
  }
  
  // To display to the user cleanly
  let displayMessage = text
  if (uploadedFiles.value.length > 0) {
    const fileNames = uploadedFiles.value.map(f => `[📎 ${f.filename}]`).join(' ')
    displayMessage = `${fileNames}\n\n${text}`
  }
  
  messages.value.push({
    role: 'user',
    content: displayMessage
  })
  
  inputMessage.value = ''
  const currentFiles = [...uploadedFiles.value]
  uploadedFiles.value = [] // clear files
  
  isLoading.value = true
  scrollToBottom()
  
  abortController = new AbortController()
  
  try {
    const payload = {
      message: finalMessage
    }
    if (route.query.id) {
      payload.conversation_id = parseInt(route.query.id)
    }
    
    const res = await axios.post(`${API_BASE}/chat`, payload, {
      signal: abortController.signal
    })
    
    abortController = null
    const taskId = res.data.task_id
    startPolling(taskId)
    
  } catch (err) {
    if (axios.isCancel(err)) {
      messages.value.push({
        role: 'assistant',
        content: '[生成已停止]'
      })
    } else {
      console.error(err)
      messages.value.push({
        role: 'assistant',
        content: '请求出错，请检查后端服务是否正常。'
      })
    }
    isLoading.value = false
    abortController = null
    scrollToBottom()
  }
}

const clearHistory = () => {
  if (isLoading.value) stopGeneration()
  if (route.query.id) {
    router.push({ name: 'chat' })
  } else {
    initChat()
  }
}

const formatContent = (content) => {
  if (!content) return ''
  
  // Extract and format tool calls
  let toolCallsHtml = ''
  let remainingContent = content
  
  // Since we prepended '触发技能: xxx' in agent.py, we can parse it out
  const toolCallRegex = /^触发技能: (.*?)\n\n/gm
  let match;
  while ((match = toolCallRegex.exec(content)) !== null) {
    toolCallsHtml += `<div class="skill-trigger-badge"><svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right:6px"><path d="M12 2v20M17 5H9.5a3.5 3.5 0 0 0 0 7h5a3.5 3.5 0 0 1 0 7H6"></path></svg>触发技能: ${match[1]}</div>`
  }
  
  // Remove tool call strings from the content to be parsed as markdown
  remainingContent = remainingContent.replace(/^触发技能: (.*?)\n\n/gm, '')
  
  // Render markdown for remaining content
  const htmlContent = DOMPurify.sanitize(marked.parse(remainingContent))
  
  return toolCallsHtml + `<div class="message-text markdown-body">${htmlContent}</div>`
}
</script>

<template>
  <div class="main-content chat-view">
    <div class="topbar">
      <div class="topbar-title">
        当前对话
        <span class="model-badge">模型: GLM-5.1</span>
      </div>
      <button class="btn btn-outline btn-sm" @click="clearHistory">
        <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 6px;"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2 2h4a2 2 0 0 1 2 2v2"></path><line x1="10" y1="11" x2="10" y2="17"></line><line x1="14" y1="11" x2="14" y2="17"></line></svg>
        开启新对话
      </button>
    </div>
    
    <div class="chat-container" ref="chatContainer">
      <div class="message-list">
        <div 
          v-for="(msg, index) in messages" 
          :key="index"
          class="message-wrapper"
          :class="{ 'is-user': msg.role === 'user' }"
        >
          <div class="message-avatar" v-if="msg.role === 'assistant'">
            <div class="avatar-icon">🤖</div>
          </div>
          
          <div class="message-content">
            <div v-if="msg.role === 'user'" class="user-bubble">
              {{ msg.content }}
            </div>
            <div v-else class="assistant-bubble" v-html="formatContent(msg.content)"></div>
          </div>
          
          <div class="message-avatar" v-if="msg.role === 'user'">
            <div class="avatar-icon user-icon">U</div>
          </div>
        </div>
        
        <div class="message-wrapper" v-if="isLoading">
          <div class="message-avatar">
            <div class="avatar-icon">🤖</div>
          </div>
          <div class="message-content">
            <div class="assistant-bubble typing-indicator">
              <span></span><span></span><span></span>
            </div>
          </div>
        </div>
      </div>
    </div>
    
    <div class="chat-input-area">
      <div class="upload-preview" v-if="uploadedFiles.length > 0">
        <div class="file-chip" v-for="(file, idx) in uploadedFiles" :key="idx">
          <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" style="margin-right: 4px;"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line><polyline points="10 9 9 9 8 9"></polyline></svg>
          <span class="file-name">{{ file.filename }}</span>
          <button class="remove-file-btn" @click="removeFile(idx)">×</button>
        </div>
      </div>
      <div class="input-wrapper">
        <input type="file" ref="fileInput" @change="handleFileUpload" style="display: none" accept="image/*,.pdf,.txt,.csv" />
        <button class="upload-btn" @click="triggerFileUpload" title="上传附件" :disabled="isUploading">
          <svg v-if="!isUploading" xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21.44 11.05l-9.19 9.19a6 6 0 0 1-8.49-8.49l9.19-9.19a4 4 0 0 1 5.66 5.66l-9.2 9.19a2 2 0 0 1-2.83-2.83l8.49-8.48"></path></svg>
          <svg v-else xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" class="spin"><line x1="12" y1="2" x2="12" y2="6"></line><line x1="12" y1="18" x2="12" y2="22"></line><line x1="4.93" y1="4.93" x2="7.76" y2="7.76"></line><line x1="16.24" y1="16.24" x2="19.07" y2="19.07"></line><line x1="2" y1="12" x2="6" y2="12"></line><line x1="18" y1="12" x2="22" y2="12"></line><line x1="4.93" y1="19.07" x2="7.76" y2="16.24"></line><line x1="16.24" y1="7.76" x2="19.07" y2="4.93"></line></svg>
        </button>
        <input 
          type="text" 
          v-model="inputMessage" 
          @keydown.enter.prevent="handleEnter"
          placeholder="给 Agent 发送消息..."
          :disabled="isLoading"
        />
        <button v-if="isLoading" class="stop-btn" @click="stopGeneration" title="停止生成">
          <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="currentColor" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect></svg>
        </button>
        <button v-else class="send-btn" :disabled="!inputMessage.trim()" @click="sendMessage">
          <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>
        </button>
      </div>
    </div>
  </div>
</template>

<style scoped>
/* Inherit standard styles from global CSS or previous setup */
.chat-view { display: flex; flex-direction: column; height: 100%; }
.chat-container { flex: 1; overflow-y: auto; padding: 32px 0; display: flex; justify-content: center; }
.message-list { width: 100%; max-width: 800px; padding: 0 24px; display: flex; flex-direction: column; gap: 24px; }
.message-wrapper { display: flex; gap: 16px; max-width: 100%; }
.message-wrapper.is-user { justify-content: flex-end; }
.message-avatar { flex-shrink: 0; }
.avatar-icon { width: 32px; height: 32px; border-radius: 50%; background-color: #e0e7ff; display: flex; align-items: center; justify-content: center; font-size: 16px; }
.user-icon { background-color: var(--primary); color: white; font-weight: 600; font-size: 14px; }
.message-content { display: flex; flex-direction: column; gap: 8px; max-width: 80%; }
.user-bubble { background-color: var(--primary); color: white; padding: 12px 16px; border-radius: 12px 2px 12px 12px; font-size: 15px; line-height: 1.5; }
.assistant-bubble { background-color: var(--panel-bg); border: 1px solid var(--border-color); padding: 16px; border-radius: 2px 12px 12px 12px; font-size: 15px; line-height: 1.6; color: var(--text-main); box-shadow: var(--shadow-sm); }
:deep(.skill-trigger-badge) { display: inline-flex; align-items: center; background-color: #eff6ff; color: var(--primary); padding: 4px 12px; border-radius: 16px; font-size: 13px; font-weight: 600; margin-bottom: 12px; border: 1px solid #bfdbfe; }
:deep(.message-text) { white-space: normal; }
:deep(.markdown-body img) { max-width: 100%; border-radius: 8px; margin: 8px 0; border: 1px solid var(--border-color); }
:deep(.markdown-body p) { margin-top: 0; margin-bottom: 8px; }
:deep(.markdown-body p:last-child) { margin-bottom: 0; }
.chat-input-area { padding: 24px; display: flex; flex-direction: column; align-items: center; background-color: var(--bg-color); }
.upload-preview { width: 100%; max-width: 800px; display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 12px; }
.file-chip { display: inline-flex; align-items: center; background-color: var(--panel-bg); border: 1px solid var(--border-color); padding: 6px 12px; border-radius: 16px; font-size: 13px; color: var(--text-main); }
.file-name { max-width: 150px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.remove-file-btn { background: none; border: none; margin-left: 6px; color: var(--text-muted); cursor: pointer; font-size: 16px; line-height: 1; padding: 0 4px; }
.remove-file-btn:hover { color: #ef4444; }
.input-wrapper { width: 100%; max-width: 800px; position: relative; display: flex; align-items: center; background-color: var(--panel-bg); border: 1px solid var(--border-color); border-radius: 12px; box-shadow: 0 4px 6px -1px rgb(0 0 0 / 0.05); transition: all 0.2s; }
.input-wrapper:focus-within { border-color: var(--primary); box-shadow: 0 0 0 3px rgba(37, 99, 235, 0.1); }
.upload-btn { background: transparent; border: none; color: var(--text-muted); cursor: pointer; padding: 0 0 0 16px; display: flex; align-items: center; justify-content: center; transition: color 0.2s; }
.upload-btn:hover { color: var(--primary); }
.upload-btn:disabled { cursor: not-allowed; opacity: 0.5; }
.spin { animation: spin 2s linear infinite; }
@keyframes spin { 100% { transform: rotate(360deg); } }
.input-wrapper input[type="text"] { flex: 1; border: none; background: transparent; padding: 16px 12px; font-size: 15px; color: var(--text-main); outline: none; }
.send-btn, .stop-btn { border: none; width: 32px; height: 32px; border-radius: 8px; display: flex; align-items: center; justify-content: center; margin-right: 12px; cursor: pointer; transition: background-color 0.2s; }
.send-btn { background-color: var(--primary); color: white; }
.stop-btn { background-color: #ef4444; color: white; }
.send-btn:disabled { background-color: #94a3b8; cursor: not-allowed; }
.send-btn:not(:disabled):hover { background-color: var(--primary-hover); }
.stop-btn:hover { background-color: #dc2626; }
.btn-sm { padding: 6px 12px; font-size: 13px; }
.typing-indicator { display: flex; align-items: center; gap: 4px; padding: 16px 20px; }
.typing-indicator span { width: 6px; height: 6px; background-color: #94a3b8; border-radius: 50%; animation: typing 1.4s infinite ease-in-out both; }
.typing-indicator span:nth-child(1) { animation-delay: -0.32s; }
.typing-indicator span:nth-child(2) { animation-delay: -0.16s; }
@keyframes typing { 0%, 80%, 100% { transform: scale(0); } 40% { transform: scale(1); } }
</style>
