<template>
  <el-autocomplete
    v-model="searchText"
    :fetch-suggestions="handleSearch"
    placeholder="搜索城市..."
    @select="handleSelect"
    clearable
  >
    <template #default="{ item }">
      <div class="search-item">
        <span class="city-name">{{ item.name }}</span>
        <span class="province">{{ item.province }}</span>
      </div>
    </template>
  </el-autocomplete>
</template>

<script setup>
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { searchCities } from '@/api/cities'

const searchText = ref('')
const router = useRouter()

const handleSearch = async (queryString, cb) => {
  if (!queryString) {
    cb([])
    return
  }
  try {
    const results = await searchCities(queryString)
    cb(results.data || [])
  } catch (error) {
    cb([])
  }
}

const handleSelect = (item) => {
  router.push(`/city/${item.qweather_id}`)
}
</script>

<style scoped>
.search-item {
  display: flex;
  justify-content: space-between;
}

.city-name {
  font-weight: bold;
}

.province {
  color: #999;
  font-size: 12px;
}
</style>