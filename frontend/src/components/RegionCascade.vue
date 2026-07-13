<template>
  <div class="region-cascade">
    <select v-model="selectedProvince" @change="onProvinceChange">
      <option value="">选择省份</option>
      <option v-for="p in provinces" :key="p" :value="p">{{ p }}</option>
    </select>
    <select v-model="selectedCity" @change="onCityChange" :disabled="!selectedProvince">
      <option value="">选择城市</option>
      <option v-for="c in cities" :key="c" :value="c">{{ c }}</option>
    </select>
    <select v-model="selectedDistrict" :disabled="!selectedCity">
      <option value="">选择区县</option>
      <option v-for="d in districts" :key="d" :value="d">{{ d }}</option>
    </select>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import client from '../api/client'

const provinces = ref<string[]>([])
const cities = ref<string[]>([])
const districts = ref<string[]>([])
const selectedProvince = ref('')
const selectedCity = ref('')
const selectedDistrict = ref('')

onMounted(async () => {
  const res = await client.get('/v1/regions/provinces')
  provinces.value = res.data.provinces
})

async function onProvinceChange() {
  selectedCity.value = ''
  selectedDistrict.value = ''
  if (!selectedProvince.value) return
  const res = await client.get('/v1/regions/cities', { params: { province: selectedProvince.value } })
  cities.value = res.data.cities
}

async function onCityChange() {
  selectedDistrict.value = ''
  if (!selectedCity.value) return
  const res = await client.get('/v1/regions/districts', { params: { province: selectedProvince.value, city: selectedCity.value } })
  districts.value = res.data.districts
}
</script>