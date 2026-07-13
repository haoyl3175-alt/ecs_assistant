import client from './client'

export interface Product {
  id: string
  name: string
  price: number
  category: string
  stock: number
  description: string
}

export async function getProducts(category?: string, search?: string): Promise<Product[]> {
  const params: Record<string, string> = {}
  if (category) params.category = category
  if (search) params.search = search

  const response = await client.get('/v1/products', { params })
  return response.data
}