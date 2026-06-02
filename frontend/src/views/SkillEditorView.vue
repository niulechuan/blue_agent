<script setup>
import { ref, onMounted, computed, shallowRef } from 'vue'
import axios from 'axios'
import { marked } from 'marked'
import DOMPurify from 'dompurify'
import { Codemirror } from 'vue-codemirror'
import { python } from '@codemirror/lang-python'
import { oneDark } from '@codemirror/theme-one-dark'
import { API_BASE } from '../config'

const skills = ref([])
const activeSkillId = ref(null)

const activeTab = ref('edit') // 'edit' or 'preview'
const activeScriptIndex = ref(0) // which script tab is open

const currentSkill = computed(() => {
  if (activeSkillId.value === 'new') {
    return newSkill.value
  }
  return skills.value.find(s => s.id === activeSkillId.value) || null
})

const renderedDescription = computed(() => {
  if (!currentSkill.value || !currentSkill.value.description) return '<p class="text-muted">暂无描述</p>'
  return DOMPurify.sanitize(marked.parse(currentSkill.value.description))
})

const newSkill = ref({
  identifier: '',
  description: '',
  enabled: true,
  parameters: [],
  scripts: []
})

const isNew = computed(() => activeSkillId.value === 'new')

// CodeMirror extensions
const cmExtensions = [python(), oneDark]

const fetchSkills = async () => {
  try {
    const res = await axios.get(`${API_BASE}/skills`)
    skills.value = res.data
    // Ensure scripts array exists
    skills.value.forEach(s => {
      if (!s.scripts) s.scripts = []
    })
    if (skills.value.length > 0 && activeSkillId.value === null) {
      activeSkillId.value = skills.value[0].id
    }
  } catch (err) {
    console.error(err)
  }
}

onMounted(() => {
  fetchSkills()
})

const createNewSkill = () => {
  newSkill.value = {
    identifier: '',
    description: '',
    enabled: true,
    parameters: [],
    scripts: []
  }
  activeSkillId.value = 'new'
  activeTab.value = 'edit'
  activeScriptIndex.value = 0
}

const selectSkill = (id) => {
  activeSkillId.value = id
  activeTab.value = 'edit'
  activeScriptIndex.value = 0
}

const addParameter = () => {
  if (currentSkill.value) {
    currentSkill.value.parameters.push({
      name: '',
      type: 'String (字符串)',
      description: '',
      required: false
    })
  }
}

const removeParameter = (index) => {
  if (currentSkill.value) {
    currentSkill.value.parameters.splice(index, 1)
  }
}

const addScript = () => {
  if (currentSkill.value) {
    currentSkill.value.scripts.push({
      name: `script_${currentSkill.value.scripts.length + 1}.py`,
      code: 'def main(**kwargs):\n    # Write your python logic here\n    return "success"'
    })
    activeScriptIndex.value = currentSkill.value.scripts.length - 1
  }
}

const removeScript = (index) => {
  if (currentSkill.value) {
    currentSkill.value.scripts.splice(index, 1)
    if (activeScriptIndex.value >= currentSkill.value.scripts.length) {
      activeScriptIndex.value = Math.max(0, currentSkill.value.scripts.length - 1)
    }
  }
}

const saveSkill = async () => {
  try {
    const payload = {
      identifier: currentSkill.value.identifier,
      description: currentSkill.value.description,
      enabled: currentSkill.value.enabled,
      parameters: currentSkill.value.parameters,
      scripts: currentSkill.value.scripts
    }
    
    if (isNew.value) {
      await axios.post(`${API_BASE}/skills`, payload)
    } else {
      await axios.put(`${API_BASE}/skills/${currentSkill.value.id}`, payload)
    }
    await fetchSkills()
    if (isNew.value) {
      const added = skills.value.find(s => s.identifier === payload.identifier)
      if (added) activeSkillId.value = added.id
    }
    alert('保存成功')
  } catch (err) {
    console.error(err)
    alert('保存失败')
  }
}

const toggleSkillEnabled = async (skill) => {
  try {
    const payload = { ...skill, enabled: !skill.enabled }
    await axios.put(`${API_BASE}/skills/${skill.id}`, payload)
    await fetchSkills()
  } catch (err) {
    console.error(err)
  }
}
</script>

<template>
  <div class="main-content">
    <div class="skill-layout">
      <!-- Secondary Sidebar -->
      <div class="skill-sidebar">
        <div class="p-4">
          <button class="btn btn-primary w-full" @click="createNewSkill">
            + 新建 Skill 技能
          </button>
        </div>
        <div class="skill-list">
          <div 
            v-for="skill in skills" 
            :key="skill.id" 
            class="skill-card"
            :class="{ active: activeSkillId === skill.id }"
            @click="selectSkill(skill.id)"
          >
            <div class="skill-card-header">
              <span class="skill-title">{{ skill.identifier }}</span>
              <input type="checkbox" :checked="skill.enabled" @click.stop="toggleSkillEnabled(skill)" />
            </div>
            <div class="skill-desc">{{ skill.description || '无描述' }}</div>
          </div>
        </div>
      </div>
      
      <!-- Edit Area -->
      <div class="skill-edit-area" v-if="currentSkill">
        <div class="edit-header">
          <h2>{{ isNew ? '新建技能' : `配置技能: ${currentSkill.identifier}` }}</h2>
          <p class="text-muted">明确的名称和描述能大幅提升大模型在 Tool-call 时的准确率。</p>
        </div>
        
        <div class="edit-body">
          <div class="form-group">
            <label class="form-label">技能唯一标识 (Identifier)</label>
            <input type="text" class="form-control" v-model="currentSkill.identifier" placeholder="如: Fetch_Weather" />
          </div>
          
          <div class="form-group md-group">
            <div class="flex justify-between align-center mb-2">
              <label class="form-label mb-0">技能意图描述 (Description)</label>
              <div class="md-tabs">
                <button class="md-tab" :class="{ active: activeTab === 'edit' }" @click="activeTab = 'edit'">编辑 Markdown</button>
                <button class="md-tab" :class="{ active: activeTab === 'preview' }" @click="activeTab = 'preview'">预览展示</button>
              </div>
            </div>
            
            <div class="md-editor-container">
              <textarea 
                v-if="activeTab === 'edit'"
                class="form-control md-textarea" 
                v-model="currentSkill.description" 
                placeholder="支持 Markdown 语法，请详细描述何时触发、功能逻辑等..."
              ></textarea>
              <div 
                v-else 
                class="form-control md-preview markdown-body" 
                v-html="renderedDescription"
              ></div>
            </div>
          </div>
          
          <div class="form-group">
            <div class="flex justify-between align-center mb-2">
              <label class="form-label mb-0">入参定义 (Parameters)</label>
              <button class="btn btn-text text-primary text-sm p-0" @click="addParameter">+ 添加参数</button>
            </div>
            
            <div class="parameters-list">
              <div v-if="currentSkill.parameters.length === 0" class="empty-state text-muted text-sm text-center p-4">
                暂无参数，点击右上角添加。
              </div>
              <div class="parameter-row" v-for="(param, index) in currentSkill.parameters" :key="index">
                <input type="text" class="form-control param-name" v-model="param.name" placeholder="参数名" />
                <select class="form-control param-type" v-model="param.type">
                  <option value="String (字符串)">String (字符串)</option>
                  <option value="Number (数字)">Number (数字)</option>
                  <option value="Boolean (布尔)">Boolean (布尔)</option>
                </select>
                <input type="text" class="form-control param-desc" v-model="param.description" placeholder="描述（如：目标城市的名称）" />
                <label class="flex align-center gap-1 text-sm param-req">
                  <input type="checkbox" v-model="param.required" /> 必填
                </label>
                <button class="btn-icon text-muted hover-danger" @click="removeParameter(index)">
                  <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><polyline points="3 6 5 6 21 6"></polyline><path d="M19 6v14a2 2 0 0 1-2 2H7a2 2 0 0 1-2-2V6m3 0V4a2 2 0 0 1 2 2h4a2 2 0 0 1 2 2v2"></path></svg>
                </button>
              </div>
            </div>
          </div>
          
          <div class="form-group" style="margin-top: 32px; border-top: 1px solid var(--border-color); padding-top: 32px;">
            <div class="flex justify-between align-center mb-4">
              <label class="form-label mb-0" style="font-size: 16px; font-weight: 600;">执行脚本 (Python Scripts)</label>
              <button class="btn btn-primary btn-sm p-0 flex-center" style="padding: 6px 12px;" @click="addScript">
                + 添加脚本
              </button>
            </div>
            <p class="text-muted mb-4" style="font-size: 13px;">辅助确定性能力的 Python 脚本。脚本环境将包含 Tool 的动态 `kwargs`。请确保入口函数为 `def main(**kwargs):`</p>
            
            <div v-if="currentSkill.scripts.length === 0" class="empty-state text-muted text-sm text-center p-4" style="background-color: var(--bg-color); border-radius: 8px; border: 1px dashed var(--border-color);">
              暂无脚本，平台将仅模拟此技能响应。点击右上角添加。
            </div>
            
            <div v-else class="scripts-container">
              <div class="script-tabs">
                <div 
                  v-for="(script, idx) in currentSkill.scripts" 
                  :key="idx" 
                  class="script-tab"
                  :class="{ active: activeScriptIndex === idx }"
                  @click="activeScriptIndex = idx"
                >
                  <input type="text" v-model="script.name" class="script-name-input" @click.stop />
                  <span class="close-tab" @click.stop="removeScript(idx)">×</span>
                </div>
              </div>
              
              <div class="script-editor-wrapper" v-if="currentSkill.scripts[activeScriptIndex]">
                <codemirror
                  v-model="currentSkill.scripts[activeScriptIndex].code"
                  placeholder="def main(**kwargs):\n    return 'success'"
                  :style="{ height: '400px', width: '100%' }"
                  :autofocus="true"
                  :indent-with-tab="true"
                  :tab-size="4"
                  :extensions="cmExtensions"
                />
              </div>
            </div>
          </div>

        </div>
        
        <div class="edit-footer">
          <button class="btn btn-outline" @click="fetchSkills">重置</button>
          <button class="btn btn-primary" @click="saveSkill">保存技能定义</button>
        </div>
      </div>
      <div v-else class="flex-center text-muted w-full h-full">
        请选择或新建一个技能
      </div>
    </div>
  </div>
</template>

<style scoped>
.skill-layout {
  display: flex;
  height: 100%;
}

.skill-sidebar {
  width: 280px;
  background-color: var(--bg-color);
  border-right: 1px solid var(--border-color);
  display: flex;
  flex-direction: column;
}

.skill-list {
  flex: 1;
  overflow-y: auto;
  padding: 0 16px 16px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.skill-card {
  background-color: var(--panel-bg);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 12px 16px;
  cursor: pointer;
  transition: all 0.2s;
}

.skill-card:hover {
  border-color: #cbd5e1;
  box-shadow: var(--shadow-sm);
}

.skill-card.active {
  border-color: var(--primary);
  box-shadow: 0 0 0 1px var(--primary);
}

.skill-card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}

.skill-title {
  font-weight: 600;
  font-size: 14px;
  color: var(--text-main);
}

.skill-desc {
  font-size: 12px;
  color: var(--text-muted);
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.skill-edit-area {
  flex: 1;
  background-color: var(--panel-bg);
  display: flex;
  flex-direction: column;
  overflow-y: auto;
}

.edit-header {
  padding: 32px 40px 24px;
  border-bottom: 1px solid var(--border-color);
}

.edit-header h2 {
  font-size: 20px;
  margin-bottom: 8px;
}

.edit-body {
  padding: 32px 40px;
  flex: 1;
  max-width: 900px;
}

.md-group {
  display: flex;
  flex-direction: column;
  flex: 1;
}

.md-tabs {
  display: flex;
  gap: 8px;
  background-color: var(--bg-color);
  padding: 4px;
  border-radius: 6px;
  border: 1px solid var(--border-color);
}

.md-tab {
  background: transparent;
  border: none;
  padding: 4px 12px;
  font-size: 12px;
  font-weight: 500;
  color: var(--text-muted);
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.2s;
}

.md-tab:hover {
  color: var(--text-main);
}

.md-tab.active {
  background-color: white;
  color: var(--primary);
  box-shadow: var(--shadow-sm);
}

.md-editor-container {
  display: flex;
  flex-direction: column;
}

.md-textarea {
  min-height: 350px !important;
  font-family: 'Menlo', 'Monaco', 'Courier New', monospace;
  line-height: 1.5;
  background-color: #fafafa;
  resize: vertical;
}

.md-preview {
  min-height: 350px;
  background-color: white;
  overflow-y: auto;
  padding: 16px;
}

/* Very basic markdown preview styling */
.markdown-body {
  font-size: 14px;
  line-height: 1.6;
}
.markdown-body h1, .markdown-body h2, .markdown-body h3 {
  margin-top: 1.5em; margin-bottom: 0.5em; font-weight: 600;
}
.markdown-body h1 { font-size: 1.5em; }
.markdown-body h2 { font-size: 1.25em; border-bottom: 1px solid var(--border-color); padding-bottom: 0.3em; }
.markdown-body p { margin-bottom: 1em; }
.markdown-body ul, .markdown-body ol { margin-bottom: 1em; padding-left: 2em; }
.markdown-body code { background-color: var(--bg-color); padding: 0.2em 0.4em; border-radius: 3px; font-family: monospace; font-size: 0.9em; }
.markdown-body pre { background-color: var(--bg-color); padding: 16px; border-radius: 8px; overflow-x: auto; margin-bottom: 1em; }
.markdown-body pre code { background-color: transparent; padding: 0; }
.markdown-body blockquote { border-left: 4px solid var(--border-color); padding-left: 1em; color: var(--text-muted); margin-bottom: 1em; }

.parameters-list {
  background-color: var(--bg-color);
  border: 1px solid var(--border-color);
  border-radius: 8px;
  padding: 8px;
}

.parameter-row {
  display: flex;
  align-items: center;
  gap: 12px;
  background-color: var(--panel-bg);
  padding: 8px 12px;
  border-radius: 6px;
  margin-bottom: 8px;
  border: 1px solid var(--border-color);
}
.parameter-row:last-child {
  margin-bottom: 0;
}

.param-name { width: 160px; }
.param-type { width: 140px; }
.param-desc { flex: 1; }
.param-req { min-width: 60px; }

/* Script Tabs */
.scripts-container {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.script-tabs {
  display: flex;
  background-color: #1e1e1e; /* Match one-dark theme header */
  overflow-x: auto;
  border-bottom: 1px solid #333;
}

.script-tab {
  display: flex;
  align-items: center;
  padding: 8px 16px;
  background-color: #252526;
  border-right: 1px solid #333;
  cursor: pointer;
  color: #969696;
}

.script-tab.active {
  background-color: #1e1e1e;
  color: white;
  border-top: 2px solid var(--primary);
}

.script-name-input {
  background: transparent;
  border: none;
  color: inherit;
  font-family: monospace;
  font-size: 13px;
  width: 120px;
  outline: none;
}

.close-tab {
  margin-left: 8px;
  font-size: 16px;
  line-height: 1;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.close-tab:hover {
  opacity: 1;
  color: #ef4444;
}

.script-editor-wrapper {
  flex: 1;
  background-color: #282c34; /* One Dark bg */
}

/* Override vue-codemirror container outline */
.cm-editor {
  height: 100%;
}
.cm-focused {
  outline: none !important;
}

.param-req { min-width: 60px; }

/* Script Tabs */
.scripts-container {
  border: 1px solid var(--border-color);
  border-radius: 8px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.script-tabs {
  display: flex;
  background-color: #1e1e1e; /* Match one-dark theme header */
  overflow-x: auto;
  border-bottom: 1px solid #333;
}

.script-tab {
  display: flex;
  align-items: center;
  padding: 8px 16px;
  background-color: #252526;
  border-right: 1px solid #333;
  cursor: pointer;
  color: #969696;
}

.script-tab.active {
  background-color: #1e1e1e;
  color: white;
  border-top: 2px solid var(--primary);
}

.script-name-input {
  background: transparent;
  border: none;
  color: inherit;
  font-family: monospace;
  font-size: 13px;
  width: 120px;
  outline: none;
}

.close-tab {
  margin-left: 8px;
  font-size: 16px;
  line-height: 1;
  opacity: 0.5;
  transition: opacity 0.2s;
}

.close-tab:hover {
  opacity: 1;
  color: #ef4444;
}

.script-editor-wrapper {
  flex: 1;
  background-color: #282c34; /* One Dark bg */
}

/* Override vue-codemirror container outline */
.cm-editor {
  height: 100%;
}
.cm-focused {
  outline: none !important;
}

.edit-footer {
  padding: 24px 40px;
  border-top: 1px solid var(--border-color);
  display: flex;
  justify-content: flex-end;
  gap: 16px;
  background-color: var(--panel-bg);
  position: sticky;
  bottom: 0;
}

/* Utilities */
.w-full { width: 100%; }
.h-full { height: 100%; }
.flex { display: flex; }
.flex-center { display: flex; align-items: center; justify-content: center; }
.justify-between { justify-content: space-between; }
.align-center { align-items: center; }
.gap-1 { gap: 4px; }
.mb-0 { margin-bottom: 0; }
.mb-2 { margin-bottom: 8px; }
.p-0 { padding: 0; }
.p-4 { padding: 16px; }
.text-sm { font-size: 12px; }
.text-muted { color: var(--text-muted); }
.text-primary { color: var(--primary); }
.btn-text { background: none; border: none; cursor: pointer; font-weight: 500; }
.btn-text:hover { text-decoration: underline; }
.hover-danger:hover { color: #ef4444; background-color: #fef2f2; }
</style>
