<script setup>
import { ref, onMounted, provide } from 'vue'
import { RouterLink, RouterView, useRouter, useRoute } from 'vue-router'
import axios from 'axios'
import { API_BASE } from './config'

const router = useRouter()
const route = useRoute()

const isChatExpanded = ref(true)
const isSettingsExpanded = ref(false)

const conversations = ref([])

const fetchConversations = async () => {
  try {
    const res = await axios.get(`${API_BASE}/conversations`)
    conversations.value = res.data
  } catch (err) {
    console.error('Failed to fetch conversations', err)
  }
}

const createNewConversation = async () => {
  // Try to navigate to empty chat. ChatView will handle it.
  router.push({ name: 'chat' })
}

const deleteConversation = async (id, event) => {
  event.stopPropagation();
  event.preventDefault();
  try {
    await axios.delete(`${API_BASE}/conversations/${id}`)
    await fetchConversations()
    if (route.query.id == id) {
      router.push({ name: 'chat' })
    }
  } catch (err) {
    console.error(err)
  }
}

onMounted(() => {
  fetchConversations()
})

// Provide the refresh function so ChatView can call it after saving a new message
provide('refreshConversations', fetchConversations)

</script>

<template>
  <div class="app-layout">
    <!-- Sidebar -->
    <aside class="main-sidebar">
      <div class="logo-area">
        <div class="logo-icon">B</div>
        <span>BlueAgent</span>
      </div>
      
      <div class="nav-menu">
        <!-- Chat Menu Header -->
        <div class="nav-header" @click="isChatExpanded = !isChatExpanded">
          <div class="flex align-center gap-2">
            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z"></path></svg>
            聊天对话
          </div>
          <svg v-if="!isChatExpanded" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          <svg v-else xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"></polyline></svg>
        </div>
        
        <!-- Chat Menu Items -->
        <div class="sub-menu" v-if="isChatExpanded">
          <button class="nav-item new-chat-btn" @click="createNewConversation" :class="{'active': route.name === 'chat' && !route.query.id}">
            + 新建对话
          </button>
          
          <RouterLink 
            v-for="conv in conversations" 
            :key="conv.id" 
            :to="{ name: 'chat', query: { id: conv.id } }" 
            class="nav-item sub-item"
            :class="{'active': route.query.id == conv.id}"
          >
            <div class="conv-title">{{ conv.title }}</div>
            <button class="btn-icon delete-btn text-muted hover-danger p-0" @click="(e) => deleteConversation(conv.id, e)">
              <svg xmlns="http://www.w3.org/2000/svg" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2 2h4a2 2 0 0 1 2 2v2"></path></svg>
            </button>
          </RouterLink>
        </div>
      </div>
      
      <div style="flex:1"></div>
      
      <!-- Settings Menu at Bottom -->
      <div class="nav-menu settings-menu">
        <div class="nav-header" @click="isSettingsExpanded = !isSettingsExpanded">
          <div class="flex align-center gap-2">
            <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="12" r="3"></circle><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 0 1 0 2.83 2 2 0 0 1-2.83 0l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-2 2 2 2 0 0 1-2-2v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 0 1-2.83 0 2 2 0 0 1 0-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1-2-2 2 2 0 0 1 2-2h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 0 1 0-2.83 2 2 0 0 1 2.83 0l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 2-2 2 2 0 0 1 2 2v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 0 1 2.83 0 2 2 0 0 1 0 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 0 1 2 2 2 2 0 0 1-2 2h-.09a1.65 1.65 0 0 0-1.51 1z"></path></svg>
            设置
          </div>
          <svg v-if="!isSettingsExpanded" xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="6 9 12 15 18 9"></polyline></svg>
          <svg v-else xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="18 15 12 9 6 15"></polyline></svg>
        </div>
        
        <div class="sub-menu" v-if="isSettingsExpanded">
          <RouterLink to="/skills" class="nav-item sub-item" :class="{'active': route.name === 'skills'}">
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14.7 6.3a1 1 0 0 0 0 1.4l1.6 1.6a1 1 0 0 0 1.4 0l3.77-3.77a6 6 0 0 1-7.94 7.94l-6.91 6.91a2.12 2.12 0 0 1-3-3l6.91-6.91a6 6 0 0 1 7.94-7.94l-3.76 3.76z"></path></svg>
            Skill 编辑器
          </RouterLink>
        </div>
      </div>
      
      <div class="version-info" style="padding: 16px; font-size: 12px; color: var(--text-muted); display:flex; justify-content:space-between; border-top: 1px solid rgba(255,255,255,0.1);">
        <span><span style="color: #10b981;">●</span> Agent 系统就绪</span>
        <span>v1.1.0</span>
      </div>
    </aside>

    <!-- Main Content -->
    <RouterView :key="route.fullPath" />
  </div>
</template>

<style scoped>
.app-layout {
  display: flex;
  width: 100%;
  height: 100%;
}

.main-sidebar {
  width: 260px;
  background-color: var(--sidebar-bg);
  color: var(--sidebar-text);
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
}

.logo-area {
  padding: 24px;
  font-size: 20px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 12px;
}

.logo-icon {
  width: 32px;
  height: 32px;
  background-color: var(--primary);
  color: white;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: bold;
}

.nav-menu {
  display: flex;
  flex-direction: column;
  padding: 0 16px;
  gap: 4px;
}

.settings-menu {
  margin-bottom: 8px;
}

.nav-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 16px;
  border-radius: 8px;
  color: var(--sidebar-text);
  font-weight: 600;
  cursor: pointer;
  transition: background-color 0.2s;
  user-select: none;
}

.nav-header:hover {
  background-color: var(--sidebar-hover);
}

.sub-menu {
  display: flex;
  flex-direction: column;
  gap: 2px;
  padding-left: 12px;
  margin-top: 4px;
  border-left: 1px solid rgba(255,255,255,0.1);
  margin-left: 16px;
}

.nav-item {
  display: flex;
  align-items: center;
  padding: 10px 16px;
  border-radius: 8px;
  color: #cbd5e1;
  text-decoration: none;
  font-weight: 500;
  font-size: 14px;
  transition: all 0.2s;
  cursor: pointer;
  border: none;
  background: transparent;
  width: 100%;
  text-align: left;
}

.nav-item.new-chat-btn {
  color: var(--primary);
  font-weight: 600;
}

.nav-item.new-chat-btn:hover {
  background-color: rgba(37, 99, 235, 0.1);
}

.nav-item.sub-item {
  justify-content: space-between;
}

.nav-item.sub-item:hover {
  background-color: var(--sidebar-hover);
  color: white;
}

.nav-item.active {
  background-color: var(--primary);
  color: white;
}

.conv-title {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
  flex: 1;
}

.delete-btn {
  opacity: 0;
  transition: opacity 0.2s;
  background: transparent;
  color: #94a3b8;
}

.nav-item.sub-item:hover .delete-btn {
  opacity: 1;
}

.delete-btn:hover {
  color: #ef4444;
}

.flex { display: flex; }
.align-center { align-items: center; }
.gap-2 { gap: 8px; }
.p-0 { padding: 0; }
</style>
