<template>
  <div class="order-card" @click="$emit('view', order)">
    <div class="order-header">
      <span class="order-id">订单 {{ order.order_id }}</span>
      <span class="order-status" :class="statusClass">{{ order.order_status }}</span>
    </div>
    <div class="order-body">
      <div class="order-items">
        <div v-for="item in order.items" :key="item.sku_id" class="order-item">
          <span>{{ item.sku_name }} × {{ item.sku_count }}</span>
        </div>
      </div>
      <div class="order-total">合计：¥{{ order.total }}</div>
    </div>
    <div class="order-footer">
      <span>{{ order.create_time }}</span>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'

const props = defineProps<{
  order: any
}>()

defineEmits<{ view: [order: any] }>()

const statusClass = computed(() => {
  const status = props.order.order_status
  if (status === '已完成' || status === '已签收') return 'status-done'
  if (status === '待发货' || status === '已支付') return 'status-pending'
  if (status === '已取消') return 'status-canceled'
  return ''
})
</script>