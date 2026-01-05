<script setup lang="ts">
import { computed } from 'vue'
import { User, Bot, Copy, Check } from 'lucide-vue-next'
import { ref } from 'vue'
import type { WebSource } from '@/types'
import WebSourcesPanel from './WebSourcesPanel.vue'

const props = defineProps<{
  role: 'user' | 'assistant'
  content: string
  sources?: Array<{
    document_id: string
    filename: string
    chunk_index: number
    score?: number
  }>
  webSources?: WebSource[]
  timestamp?: string
}>()

const copied = ref(false)

const formattedContent = computed(() => {
  // Convert markdown-like formatting
  return props.content
    .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.*?)\*/g, '<em>$1</em>')
    .replace(/`(.*?)`/g, '<code class="bg-surface-100 px-1 rounded">$1</code>')
    .replace(/\n/g, '<br>')
})

async function copyToClipboard() {
  try {
    await navigator.clipboard.writeText(props.content)
    copied.value = true
    setTimeout(() => copied.value = false, 2000)
  } catch (e) {
    console.error('Copy failed:', e)
  }
}

function formatTime(timestamp: string) {
  if (!timestamp) return ''
  const date = new Date(timestamp)
  return date.toLocaleTimeString('vi-VN', { hour: '2-digit', minute: '2-digit' })
}
</script>

<template>
  <div 
    class="group flex gap-3 animate-fade-in"
    :class="role === 'user' ? 'flex-row-reverse' : 'flex-row'"
  >
    <!-- Avatar -->
    <div 
      class="w-8 h-8 rounded-full flex items-center justify-center flex-shrink-0"
      :class="role === 'user' ? 'bg-primary-100' : 'bg-surface-100'"
    >
      <User v-if="role === 'user'" class="w-4 h-4 text-primary-600" />
      <Bot v-else class="w-4 h-4 text-surface-600" />
    </div>
    
    <!-- Message Content -->
    <div class="flex flex-col max-w-[80%]" :class="role === 'user' ? 'items-end' : 'items-start'">
      <div
        class="px-4 py-3 rounded-2xl"
        :class="role === 'user' 
          ? 'bg-primary-600 text-white rounded-br-md' 
          : 'bg-white border border-surface-200 text-surface-800 rounded-bl-md shadow-sm'"
      >
        <div v-html="formattedContent" class="whitespace-pre-wrap"></div>
        
        <!-- Sources -->
        <div 
          v-if="sources?.length && role === 'assistant'" 
          class="mt-3 pt-3 border-t"
          :class="role === 'user' ? 'border-primary-500' : 'border-surface-200'"
        >
          <p class="text-xs opacity-70 mb-2">📚 Nguồn tham khảo:</p>
          <div class="space-y-1">
            <div 
              v-for="source in sources.slice(0, 3)" 
              :key="source.document_id + source.chunk_index"
              class="text-xs rounded px-2 py-1"
              :class="role === 'user' ? 'bg-primary-500' : 'bg-surface-50'"
            >
              📄 {{ source.filename }}
              <span v-if="source.score" class="opacity-60">
                ({{ (source.score * 100).toFixed(0) }}%)
              </span>
            </div>
          </div>
        </div>
        
        <!-- Web Sources (CRAG) -->
        <WebSourcesPanel 
          v-if="webSources?.length && role === 'assistant'" 
          :sources="webSources" 
        />
      </div>
      
      <!-- Actions & Timestamp -->
      <div 
        class="flex items-center gap-2 mt-1 px-2"
        :class="role === 'user' ? 'flex-row-reverse' : 'flex-row'"
      >
        <span v-if="timestamp" class="text-xs text-surface-400">
          {{ formatTime(timestamp) }}
        </span>
        
        <button
          v-if="role === 'assistant'"
          @click="copyToClipboard"
          class="opacity-0 group-hover:opacity-100 p-1 hover:bg-surface-100 rounded transition-all"
          :title="copied ? 'Đã copy!' : 'Copy'"
        >
          <Check v-if="copied" class="w-3 h-3 text-green-500" />
          <Copy v-else class="w-3 h-3 text-surface-400" />
        </button>
      </div>
    </div>
  </div>
</template>
