<template>
  <div class="orders-page">
    <div class="orders-header">
      <h1>我的订单</h1>
      <p class="orders-hint">可以向智能客服询问订单相关问题</p>
    </div>
    <div class="orders-content">
      <div v-if="loading" class="orders-loading">加载中...</div>
      <div v-else-if="orders.length === 0" class="orders-empty">
        <div class="empty-icon">📦</div>
        <p>暂无订单</p>
        <p class="empty-hint">试试向智能客服查询订单</p>
      </div>
      <div v-else class="orders-list">
        <div v-for="order in orders" :key="order.order_id" class="order-card" @click="selectedOrder = order">
          <div class="order-header">
            <span class="order-id">订单 {{ order.order_id }}</span>
            <span class="order-status">{{ order.order_status }}</span>
          </div>
          <div class="order-details">
            <div v-for="item in order.items" :key="item.sku_id" class="order-item">
              <span>{{ item.sku_name }} × {{ item.sku_count }}</span>
              <span>¥{{ item.final_amount }}</span>
            </div>
          </div>
          <div class="order-footer">
            <span class="order-total">合计：¥{{ order.total }}</span>
            <span class="order-time">{{ order.create_time }}</span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import client from '../api/client'

const orders = ref<any[]>([])
const loading = ref(false)
const selectedOrder = ref<any>(null)

onMounted(async () => {
  loading.value = true
  try {
    const res = await client.get('/v1/orders')
    orders.value = res.data
  } catch {
    // 订单列表仅展示，通过智能客服查询
  } finally {
    loading.value = false
  }
})
</script>