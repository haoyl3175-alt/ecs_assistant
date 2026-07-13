<template>
  <div class="home-page">
    <header class="header">
      <div class="header-inner">
        <div class="brand" @click="router.push('/')">
          <svg viewBox="0 0 40 40" fill="none" class="logo-icon">
            <rect width="40" height="40" rx="10" fill="#6366f1"/>
            <path d="M12 20L18 26L28 14" stroke="white" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>
          </svg>
          <span>智选商城</span>
        </div>
        <div class="search-bar">
          <svg class="search-icon" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clip-rule="evenodd"/></svg>
          <input v-model="searchQuery" type="text" placeholder="搜索商品、品牌、类目..." @keydown.enter="handleSearch" />
          <button class="btn-search" @click="handleSearch">搜索</button>
        </div>
        <div class="header-actions">
          <router-link to="/orders" class="action-link">
            <svg viewBox="0 0 20 20" fill="currentColor"><path d="M9 2a1 1 0 000 2h2a1 1 0 100-2H9z"/><path fill-rule="evenodd" d="M4 5a2 2 0 012-2 3 3 0 003 3h2a3 3 0 003-3 2 2 0 012 2v11a2 2 0 01-2 2H6a2 2 0 01-2-2V5zm3 4a1 1 0 000 2h.01a1 1 0 100-2H7zm3 0a1 1 0 000 2h3a1 1 0 100-2h-3zm-3 4a1 1 0 100 2h.01a1 1 0 100-2H7zm3 0a1 1 0 100 2h3a1 1 0 100-2h-3z" clip-rule="evenodd"/></svg>
            我的订单
          </router-link>
          <div class="user-dropdown" @click="showUserMenu = !showUserMenu">
            <div class="avatar">{{ auth.username?.[0]?.toUpperCase() || 'U' }}</div>
            <span>{{ auth.username }}</span>
            <div class="dropdown-menu" v-if="showUserMenu">
              <div class="dropdown-item" @click="handleLogout">退出登录</div>
            </div>
          </div>
        </div>
      </div>
    </header>

    <nav class="category-nav">
      <div class="category-inner">
        <div class="category-item" :class="{ active: activeCategory === 'all' && activeSubCategory === '' }" @click="selectCategory('all')">全部商品</div>
        <div class="category-item" :class="{ active: activeCategory === '数码' && activeSubCategory === '' }" @click="selectCategory('数码')">数码</div>
        <div class="category-item" :class="{ active: activeCategory === '服装' && activeSubCategory === '' }" @click="selectCategory('服装')">服装</div>
        <div class="category-item" :class="{ active: activeCategory === '美妆' && activeSubCategory === '' }" @click="selectCategory('美妆')">美妆</div>
        <div class="category-item" :class="{ active: activeCategory === '食品' && activeSubCategory === '' }" @click="selectCategory('食品')">食品</div>
        <div class="category-item" :class="{ active: activeCategory === '家具' && activeSubCategory === '' }" @click="selectCategory('家具')">家具</div>
        <div class="category-item" :class="{ active: activeCategory === '图书' && activeSubCategory === '' }" @click="selectCategory('图书')">图书</div>
        <div class="category-item" :class="{ active: activeCategory === '母婴' && activeSubCategory === '' }" @click="selectCategory('母婴')">母婴</div>
      </div>
      <div v-if="currentSubCategories.length" class="subcategory-inner">
        <div
          v-for="sub in currentSubCategories"
          :key="sub.key"
          class="subcategory-item"
          :class="{ active: activeSubCategory === sub.key }"
          @click="selectSubCategory(sub.key)"
        >
          <span class="subcategory-icon">{{ sub.icon }}</span>
          {{ sub.label }}
        </div>
      </div>
    </nav>

    <section class="banner">
      <div class="banner-content">
        <div>
          <h2>多智能体客服</h2>
          <p>6 大专业智能体协同服务，7×24小时在线</p>
          <div class="banner-tags">
            <span class="banner-tag">🧠 订单助手</span>
            <span class="banner-tag">🚚 物流助手</span>
            <span class="banner-tag">🔄 售后助手</span>
            <span class="banner-tag">📱 商品助手</span>
          </div>
        </div>
      </div>
    </section>

    <section class="products-section">
      <div class="section-header">
        <h2>热门推荐</h2>
        <div class="sort-tabs">
          <span :class="{ active: sortBy === 'default' }" @click="sortBy = 'default'">综合排序</span>
          <span :class="{ active: sortBy === 'sales' }" @click="sortBy = 'sales'">销量</span>
          <span :class="{ active: sortBy === 'price' }" @click="sortBy = 'price'">价格</span>
        </div>
      </div>
      <div class="products-grid">
        <div v-for="product in filteredProducts" :key="product.id" class="product-card" @click="viewProduct(product)">
          <div class="product-image" :style="{ background: getCategoryColor(product.category) }">
            <span class="product-emoji">{{ getCategoryEmoji(product.category) }}</span>
          </div>
          <div class="product-info">
            <h3 class="product-name">{{ product.name }}</h3>
            <p class="product-desc">{{ product.description }}</p>
            <div class="product-bottom">
              <div class="product-price">
                <span class="price-symbol">¥</span>
                <span class="price-value">{{ product.price }}</span>
              </div>
              <div class="product-stock">库存 {{ product.stock }}</div>
            </div>
            <div class="product-actions">
              <button class="btn-cart" @click.stop="addToCart(product)">加入购物车</button>
              <button class="btn-buy" @click.stop="buyNow(product)">立即购买</button>
            </div>
          </div>
        </div>
      </div>
    </section>

    <footer class="footer">
      <div class="footer-inner">
        <div class="footer-col"><h4>购物指南</h4><p>购物流程</p><p>会员介绍</p><p>生活旅行</p></div>
        <div class="footer-col"><h4>配送方式</h4><p>上门自提</p><p>配送服务</p><p>配送费收取</p></div>
        <div class="footer-col"><h4>售后服务</h4><p>退换货政策</p><p>退换货流程</p><p>价格保护</p></div>
        <div class="footer-col"><h4>关于我们</h4><p>联系我们</p><p>招贤纳士</p><p>商家入驻</p></div>
      </div>
      <div class="footer-bottom">
        <p>© 2026 智选商城 版权所有 | 基于 LangGraph 多智能体架构 | Milvus + Neo4j + MySQL</p>
      </div>
    </footer>

    <!-- 商品详情弹窗 -->
    <div class="modal-overlay" v-if="selectedProduct" @click.self="selectedProduct = null">
      <div class="modal-content">
        <button class="modal-close" @click="selectedProduct = null">×</button>
        <div class="modal-body">
          <div class="modal-image" :style="{ background: getCategoryColor(selectedProduct.category) }">
            <span class="product-emoji large">{{ getCategoryEmoji(selectedProduct.category) }}</span>
          </div>
          <div class="modal-info">
            <h2>{{ selectedProduct.name }}</h2>
            <p class="modal-desc">{{ selectedProduct.description }}</p>
            <div class="modal-price">
              <span class="price-symbol">¥</span>
              <span class="price-value large">{{ selectedProduct.price }}</span>
            </div>
            <div class="modal-specs">
              <div class="spec-row"><span class="spec-label">商品ID</span><span class="spec-value">{{ selectedProduct.id }}</span></div>
              <div class="spec-row"><span class="spec-label">分类</span><span class="spec-value">{{ selectedProduct.category }}</span></div>
              <div class="spec-row"><span class="spec-label">库存</span><span class="spec-value">{{ selectedProduct.stock }}</span></div>
            </div>
            <div class="modal-actions">
              <button class="btn-cart" @click="addToCart(selectedProduct)">加入购物车</button>
              <button class="btn-buy" @click="buyNow(selectedProduct)">立即购买</button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- 下单弹窗 -->
    <div class="order-overlay" v-if="showOrderForm" @click.self="cancelOrder">
      <div class="order-dialog">
        <button class="modal-close" @click="cancelOrder">×</button>
        <h2>确认订单</h2>
        <div class="order-product">
          <div class="order-product-image" :style="{ background: getCategoryColor(orderProduct?.category || '') }">
            <span class="product-emoji">{{ getCategoryEmoji(orderProduct?.category || '') }}</span>
          </div>
          <div class="order-product-info">
            <h3>{{ orderProduct?.name }}</h3>
            <p class="order-product-price">¥{{ orderProduct?.price }}</p>
          </div>
        </div>
        <div class="order-field">
          <label>购买数量</label>
          <div class="qty-selector">
            <button class="qty-btn" @click="orderQty > 1 && orderQty--" :disabled="orderQty <= 1">−</button>
            <input v-model.number="orderQty" type="number" min="1" :max="orderProduct?.stock || 1" class="qty-input" />
            <button class="qty-btn" @click="orderQty < (orderProduct?.stock || 1) && orderQty++" :disabled="orderQty >= (orderProduct?.stock || 1)">+</button>
            <span class="qty-stock">库存 {{ orderProduct?.stock }}</span>
          </div>
        </div>
        <div class="order-field">
          <label>收货地址</label>
          <div v-if="addresses.length === 0 && !showAddressForm" class="no-address">
            暂无收货地址，<a href="#" class="add-address-link" @click.prevent="showAddressForm = true">点此添加</a>
          </div>
          <div v-if="showAddressForm" class="address-form">
            <div class="address-form-row">
              <input v-model="newAddress.receiver_name" placeholder="收货人姓名" class="addr-input" />
              <input v-model="newAddress.receiver_phone" placeholder="收货人电话" class="addr-input" />
            </div>
            <div class="address-form-row">
              <input v-model="newAddress.province" placeholder="省（如 广东省）" class="addr-input" />
              <input v-model="newAddress.city" placeholder="市（如 深圳市）" class="addr-input" />
              <input v-model="newAddress.district" placeholder="区（如 南山区）" class="addr-input" />
            </div>
            <div class="address-form-row">
              <input v-model="newAddress.street_address" placeholder="详细地址" class="addr-input addr-input-wide" />
            </div>
            <div class="address-form-actions">
              <button class="btn-addr-cancel" @click="cancelAddressForm">取消</button>
              <button class="btn-addr-save" @click="saveAddress" :disabled="addressSubmitting">
                {{ addressSubmitting ? '保存中...' : '保存地址' }}
              </button>
            </div>
            <div v-if="addressError" class="address-error">{{ addressError }}</div>
          </div>
          <div v-for="addr in addresses" :key="addr.receive_id" class="address-item" :class="{ selected: selectedAddressId === addr.receive_id }" @click="selectedAddressId = addr.receive_id">
            <div class="address-radio">
              <div class="radio-circle" :class="{ checked: selectedAddressId === addr.receive_id }"></div>
            </div>
            <div class="address-info">
              <div class="address-name">
                <span>{{ addr.receiver_name }}</span>
                <span class="address-phone">{{ addr.receiver_phone }}</span>
              </div>
              <div class="address-detail">{{ addr.full_address }}</div>
            </div>
          </div>
        </div>
        <div class="order-summary">
          <div class="summary-row">
            <span>商品金额</span>
            <span>¥{{ (orderProduct ? orderProduct.price * orderQty : 0).toFixed(2) }}</span>
          </div>
          <div class="summary-row">
            <span>运费</span>
            <span>免运费</span>
          </div>
          <div class="summary-row total">
            <span>合计</span>
            <span class="total-price">¥{{ (orderProduct ? orderProduct.price * orderQty : 0).toFixed(2) }}</span>
          </div>
        </div>
        <div class="order-actions">
          <button class="btn-cancel" @click="cancelOrder">取消</button>
          <button class="btn-submit" @click="submitOrder" :disabled="submitting || !selectedAddressId">
            {{ submitting ? '提交中...' : '提交订单' }}
          </button>
        </div>
        <div v-if="orderError" class="order-error">{{ orderError }}</div>
        <div v-if="orderSuccess" class="order-success">
          ✅ {{ orderSuccess }}
          <button class="btn-view-order" @click="router.push('/orders')">查看订单</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { getProducts, type Product } from '../api/products'
import { getAddresses, createOrder, createAddress, type Address } from '../api/orders'

const router = useRouter()
const auth = useAuthStore()
const searchQuery = ref('')
const activeCategory = ref('all')
const activeSubCategory = ref('')
const sortBy = ref('default')
const showUserMenu = ref(false)
const selectedProduct = ref<any>(null)
const products = ref<Product[]>([])
const loading = ref(false)
const error = ref<string | null>(null)

// ── 下单状态 ──
const showOrderForm = ref(false)
const orderProduct = ref<any>(null)
const orderQty = ref(1)
const addresses = ref<Address[]>([])
const selectedAddressId = ref('')
const submitting = ref(false)
const orderError = ref<string | null>(null)
const orderSuccess = ref<string | null>(null)

// ── 新增地址表单 ──
const showAddressForm = ref(false)
const newAddress = ref({
  receiver_name: '',
  receiver_phone: '',
  province: '',
  city: '',
  district: '',
  street_address: '',
})
const addressSubmitting = ref(false)
const addressError = ref<string | null>(null)

// ── 二级分类定义 ──
interface SubCategory {
  key: string
  label: string
  icon: string
}

const categorySubMap: Record<string, SubCategory[]> = {
  '数码': [
    { key: '手机', label: '手机', icon: '📱' },
    { key: '电脑', label: '电脑', icon: '💻' },
    { key: '耳机', label: '耳机', icon: '🎧' },
    { key: '相机', label: '相机', icon: '📷' },
    { key: '智能穿戴', label: '智能穿戴', icon: '⌚' },
  ],
  '服装': [
    { key: '男装', label: '男装', icon: '👔' },
    { key: '女装', label: '女装', icon: '👗' },
    { key: '童装', label: '童装', icon: '👕' },
    { key: '运动装', label: '运动装', icon: '🏃' },
  ],
  '美妆': [
    { key: '护肤', label: '护肤', icon: '🧴' },
    { key: '彩妆', label: '彩妆', icon: '💄' },
    { key: '香水', label: '香水', icon: '🌸' },
    { key: '身体护理', label: '身体护理', icon: '🧼' },
  ],
  '母婴': [
    { key: '奶粉', label: '奶粉', icon: '🍼' },
    { key: '纸尿裤', label: '纸尿裤', icon: '👶' },
    { key: '童装', label: '童装', icon: '👚' },
    { key: '玩具', label: '玩具', icon: '🧸' },
    { key: '孕婴用品', label: '孕婴用品', icon: '🤰' },
  ],
}

const currentSubCategories = computed(() => {
  if (activeCategory.value === 'all') return []
  return categorySubMap[activeCategory.value] || []
})

function selectCategory(cat: string) {
  activeCategory.value = cat
  activeSubCategory.value = ''
}

function selectSubCategory(sub: string) {
  activeSubCategory.value = sub
}

async function fetchProducts() {
  loading.value = true
  error.value = null
  try {
    const category = activeSubCategory.value || (activeCategory.value !== 'all' ? activeCategory.value : undefined)
    const search = searchQuery.value || undefined
    products.value = await getProducts(category, search)
  } catch (e: any) {
    error.value = e.message || '获取商品列表失败'
  } finally {
    loading.value = false
  }
}

onMounted(() => { fetchProducts() })

const filteredProducts = computed(() => {
  const list = products.value
  if (sortBy.value === 'price') {
    return [...list].sort((a, b) => a.price - b.price)
  }
  if (sortBy.value === 'sales') {
    return [...list].sort((a, b) => b.stock - a.stock)
  }
  return list
})

watch([activeCategory, activeSubCategory, searchQuery], () => { fetchProducts() })

function handleSearch() { fetchProducts() }
function viewProduct(product: any) { selectedProduct.value = product }
function addToCart(product: any) { alert(`已将 ${product.name} 加入购物车`) }

async function buyNow(product: any) {
  orderProduct.value = product
  orderQty.value = 1
  selectedAddressId.value = ''
  orderError.value = null
  orderSuccess.value = null
  submitting.value = false
  showOrderForm.value = true
  try {
    addresses.value = await getAddresses()
    if (addresses.value.length > 0) {
      selectedAddressId.value = addresses.value[0].receive_id
    }
  } catch (e: any) {
    orderError.value = '加载地址失败：' + (e.response?.data?.detail || e.message)
  }
}

function cancelOrder() {
  showOrderForm.value = false
  orderProduct.value = null
  orderError.value = null
  orderSuccess.value = null
  showAddressForm.value = false
  newAddress.value = { receiver_name: '', receiver_phone: '', province: '', city: '', district: '', street_address: '' }
  addressError.value = null
}

function cancelAddressForm() {
  showAddressForm.value = false
  newAddress.value = { receiver_name: '', receiver_phone: '', province: '', city: '', district: '', street_address: '' }
  addressError.value = null
}

async function saveAddress() {
  const addr = newAddress.value
  if (!addr.receiver_name || !addr.receiver_phone || !addr.province || !addr.city || !addr.district || !addr.street_address) {
    addressError.value = '请填写完整的收货地址'
    return
  }
  addressSubmitting.value = true
  addressError.value = null
  try {
    const result = await createAddress(addr)
    // 重新加载地址列表
    addresses.value = await getAddresses()
    if (addresses.value.length > 0) {
      selectedAddressId.value = addresses.value[0].receive_id
    }
    showAddressForm.value = false
    newAddress.value = { receiver_name: '', receiver_phone: '', province: '', city: '', district: '', street_address: '' }
  } catch (e: any) {
    addressError.value = e.response?.data?.detail || '保存地址失败：' + e.message
  } finally {
    addressSubmitting.value = false
  }
}

async function submitOrder() {
  if (!orderProduct.value || !selectedAddressId.value) return
  submitting.value = true
  orderError.value = null
  try {
    const result = await createOrder({
      sku_id: orderProduct.value.id,
      sku_count: orderQty.value,
      receive_id: selectedAddressId.value,
    })
    orderSuccess.value = result.message
  } catch (e: any) {
    orderError.value = e.response?.data?.detail || '下单失败：' + e.message
  } finally {
    submitting.value = false
  }
}

function handleLogout() { auth.logout(); router.push('/login') }

function getCategoryColor(category: string): string {
  const colorMap: Record<string, string> = {
    '数码': 'linear-gradient(135deg, #2d3436 0%, #636e72 100%)',
    '手机': 'linear-gradient(135deg, #2d3436 0%, #636e72 100%)',
    '电脑': 'linear-gradient(135deg, #34495e 0%, #2c3e50 100%)',
    '耳机': 'linear-gradient(135deg, #2d3436 0%, #6c5ce7 100%)',
    '相机': 'linear-gradient(135deg, #1a1a2e 0%, #16213e 100%)',
    '智能穿戴': 'linear-gradient(135deg, #2d3436 0%, #0984e3 100%)',
    '服装': 'linear-gradient(135deg, #fd79a8 0%, #e84393 100%)',
    '男装': 'linear-gradient(135deg, #74b9ff 0%, #0984e3 100%)',
    '女装': 'linear-gradient(135deg, #fd79a8 0%, #e84393 100%)',
    '运动装': 'linear-gradient(135deg, #00b894 0%, #00cec9 100%)',
    '美妆': 'linear-gradient(135deg, #e17055 0%, #d63031 100%)',
    '护肤': 'linear-gradient(135deg, #fd79a8 0%, #e84393 100%)',
    '彩妆': 'linear-gradient(135deg, #e17055 0%, #d63031 100%)',
    '香水': 'linear-gradient(135deg, #a29bfe 0%, #6c5ce7 100%)',
    '身体护理': 'linear-gradient(135deg, #00b894 0%, #00cec9 100%)',
    '食品': 'linear-gradient(135deg, #00b894 0%, #00cec9 100%)',
    '家具': 'linear-gradient(135deg, #a29bfe 0%, #6c5ce7 100%)',
    '图书': 'linear-gradient(135deg, #74b9ff 0%, #0984e3 100%)',
    '母婴': 'linear-gradient(135deg, #fdcb6e 0%, #f39c12 100%)',
    '奶粉': 'linear-gradient(135deg, #fdcb6e 0%, #f39c12 100%)',
    '纸尿裤': 'linear-gradient(135deg, #e17055 0%, #d63031 100%)',
    '童装': 'linear-gradient(135deg, #fd79a8 0%, #e84393 100%)',
    '玩具': 'linear-gradient(135deg, #00b894 0%, #00cec9 100%)',
    '孕婴用品': 'linear-gradient(135deg, #a29bfe 0%, #6c5ce7 100%)',
  }
  return colorMap[category] || 'linear-gradient(135deg, #636e72 0%, #2d3436 100%)'
}

function getCategoryEmoji(category: string): string {
  const emojiMap: Record<string, string> = {
    '数码': '📱', '手机': '📱', '电脑': '💻', '耳机': '🎧', '相机': '📷', '智能穿戴': '⌚',
    '服装': '👕', '男装': '👔', '女装': '👗', '运动装': '🏃',
    '美妆': '💄', '护肤': '🧴', '彩妆': '💄', '香水': '🌸', '身体护理': '🧼',
    '食品': '🍎',
    '家具': '🪑',
    '图书': '📚',
    '母婴': '🍼', '奶粉': '🍼', '纸尿裤': '👶', '童装': '👚', '玩具': '🧸', '孕婴用品': '🤰',
  }
  return emojiMap[category] || '📦'
}
</script>

<style scoped>
/* ── 下单弹窗 ── */
.order-overlay {
  position: fixed;
  top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0, 0, 0, 0.5);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 2000;
  padding: 16px;
}

.order-dialog {
  background: #fff;
  border-radius: 16px;
  padding: 32px;
  max-width: 520px;
  width: 100%;
  max-height: 90vh;
  overflow-y: auto;
  position: relative;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.15);
}

.order-dialog h2 {
  margin: 0 0 20px;
  font-size: 20px;
  font-weight: 600;
  color: #1a1a2e;
}

.order-product {
  display: flex;
  gap: 16px;
  padding: 16px;
  background: #f8f9fa;
  border-radius: 12px;
  margin-bottom: 20px;
}

.order-product-image {
  width: 72px;
  height: 72px;
  border-radius: 10px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  font-size: 32px;
}

.order-product-info h3 {
  margin: 0 0 4px;
  font-size: 15px;
  font-weight: 500;
  color: #1a1a2e;
}

.order-product-price {
  color: #e74c3c;
  font-size: 18px;
  font-weight: 600;
}

.order-field {
  margin-bottom: 20px;
}

.order-field label {
  display: block;
  font-size: 14px;
  font-weight: 500;
  color: #555;
  margin-bottom: 8px;
}

.qty-selector {
  display: flex;
  align-items: center;
  gap: 0;
}

.qty-btn {
  width: 36px;
  height: 36px;
  border: 1px solid #ddd;
  background: #f5f5f5;
  font-size: 18px;
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #333;
  transition: background 0.15s;
}

.qty-btn:first-child {
  border-radius: 8px 0 0 8px;
}

.qty-btn:last-child {
  border-radius: 0 8px 8px 0;
}

.qty-btn:hover:not(:disabled) {
  background: #e8e8e8;
}

.qty-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}

.qty-input {
  width: 60px;
  height: 36px;
  border: 1px solid #ddd;
  border-left: none;
  border-right: none;
  text-align: center;
  font-size: 15px;
  outline: none;
  -moz-appearance: textfield;
}

.qty-input::-webkit-inner-spin-button,
.qty-input::-webkit-outer-spin-button {
  -webkit-appearance: none;
}

.qty-stock {
  margin-left: 12px;
  font-size: 13px;
  color: #999;
}

.no-address {
  padding: 12px;
  background: #fff3cd;
  border-radius: 8px;
  color: #856404;
  font-size: 14px;
}

.add-address-link {
  color: #6366f1;
  font-weight: 500;
  text-decoration: underline;
}

.address-form {
  padding: 12px;
  background: #f8f9fa;
  border-radius: 10px;
  border: 1px dashed #ccc;
}

.address-form-row {
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}

.addr-input {
  flex: 1;
  padding: 8px 12px;
  border: 1px solid #ddd;
  border-radius: 6px;
  font-size: 13px;
  outline: none;
  transition: border-color 0.15s;
  box-sizing: border-box;
}

.addr-input:focus {
  border-color: #6366f1;
}

.addr-input-wide {
  width: 100%;
}

.address-form-actions {
  display: flex;
  gap: 8px;
  margin-top: 4px;
}

.btn-addr-cancel {
  padding: 6px 16px;
  border: 1px solid #ddd;
  border-radius: 6px;
  background: #fff;
  font-size: 13px;
  cursor: pointer;
  color: #555;
}

.btn-addr-cancel:hover {
  background: #f5f5f5;
}

.btn-addr-save {
  padding: 6px 16px;
  border: none;
  border-radius: 6px;
  background: #6366f1;
  color: #fff;
  font-size: 13px;
  cursor: pointer;
}

.btn-addr-save:hover:not(:disabled) {
  background: #5457e5;
}

.btn-addr-save:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.address-error {
  margin-top: 8px;
  padding: 6px 10px;
  background: #fde8e8;
  border-radius: 6px;
  color: #c0392b;
  font-size: 13px;
}

.address-item {
  display: flex;
  gap: 12px;
  padding: 12px;
  border: 1px solid #e8e8e8;
  border-radius: 10px;
  margin-bottom: 8px;
  cursor: pointer;
  transition: all 0.15s;
}

.address-item:hover {
  border-color: #6366f1;
  background: #f8f8ff;
}

.address-item.selected {
  border-color: #6366f1;
  background: #f0f0ff;
}

.address-radio {
  display: flex;
  align-items: flex-start;
  padding-top: 2px;
}

.radio-circle {
  width: 18px;
  height: 18px;
  border: 2px solid #ccc;
  border-radius: 50%;
  transition: all 0.15s;
}

.radio-circle.checked {
  border-color: #6366f1;
  background: #6366f1;
  box-shadow: inset 0 0 0 4px #fff;
}

.address-info {
  flex: 1;
  min-width: 0;
}

.address-name {
  font-size: 14px;
  font-weight: 500;
  color: #1a1a2e;
  margin-bottom: 2px;
}

.address-phone {
  font-weight: 400;
  color: #888;
  margin-left: 8px;
}

.address-detail {
  font-size: 13px;
  color: #666;
  line-height: 1.4;
}

.order-summary {
  padding: 16px;
  background: #f8f9fa;
  border-radius: 10px;
  margin-bottom: 20px;
}

.summary-row {
  display: flex;
  justify-content: space-between;
  font-size: 14px;
  color: #555;
  margin-bottom: 8px;
}

.summary-row.total {
  font-size: 16px;
  font-weight: 600;
  color: #1a1a2e;
  margin-bottom: 0;
  padding-top: 8px;
  border-top: 1px solid #e8e8e8;
}

.total-price {
  color: #e74c3c;
  font-size: 20px;
}

.order-actions {
  display: flex;
  gap: 12px;
  margin-bottom: 12px;
}

.btn-cancel {
  flex: 1;
  height: 44px;
  border: 1px solid #ddd;
  border-radius: 10px;
  background: #fff;
  font-size: 15px;
  cursor: pointer;
  color: #555;
  transition: background 0.15s;
}

.btn-cancel:hover {
  background: #f5f5f5;
}

.btn-submit {
  flex: 2;
  height: 44px;
  border: none;
  border-radius: 10px;
  background: linear-gradient(135deg, #6366f1, #8b5cf6);
  color: #fff;
  font-size: 15px;
  font-weight: 500;
  cursor: pointer;
  transition: opacity 0.15s;
}

.btn-submit:hover:not(:disabled) {
  opacity: 0.9;
}

.btn-submit:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.order-error {
  padding: 10px;
  background: #fde8e8;
  border-radius: 8px;
  color: #c0392b;
  font-size: 14px;
  margin-bottom: 12px;
}

.order-success {
  padding: 12px;
  background: #e8f8e8;
  border-radius: 8px;
  color: #27ae60;
  font-size: 14px;
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}

.btn-view-order {
  margin-left: auto;
  padding: 6px 16px;
  border: 1px solid #27ae60;
  border-radius: 6px;
  background: #fff;
  color: #27ae60;
  font-size: 13px;
  cursor: pointer;
  transition: all 0.15s;
}

.btn-view-order:hover {
  background: #27ae60;
  color: #fff;
}
</style>