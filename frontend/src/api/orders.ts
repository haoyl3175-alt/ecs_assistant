import client from './client'

export interface Address {
  receive_id: string
  receiver_name: string
  receiver_phone: string
  province: string
  city: string
  district: string
  street_address: string
  full_address: string
}

export interface OrderItem {
  sku_id: string
  sku_name: string
  sku_count: number
  total_amount: number
  final_amount: number
}

export interface Order {
  order_id: string
  order_status: string
  create_time: string
  total: number
  items: OrderItem[]
}

export interface CreateOrderRequest {
  sku_id: string
  sku_count: number
  receive_id: string
}

export interface CreateOrderResponse {
  order_id: string
  order_status: string
  message: string
}

export async function getOrders(): Promise<Order[]> {
  const res = await client.get('/v1/orders')
  return res.data
}

export interface CreateAddressRequest {
  receiver_name: string
  receiver_phone: string
  province: string
  city: string
  district: string
  street_address: string
}

export async function getAddresses(): Promise<Address[]> {
  const res = await client.get('/v1/orders/addresses')
  return res.data
}

export async function createAddress(data: CreateAddressRequest): Promise<{ receive_id: string; message: string }> {
  const res = await client.post('/v1/orders/addresses', data)
  return res.data
}

export async function createOrder(data: CreateOrderRequest): Promise<CreateOrderResponse> {
  const res = await client.post('/v1/orders', data)
  return res.data
}