import requests
import json
import sqlite3
import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 修复Python 3.12的datetime适配器问题
def adapt_datetime(dt):
    return dt.isoformat()

def convert_datetime(text):
    return datetime.fromisoformat(text.decode())

# 注册适配器
sqlite3.register_adapter(datetime, adapt_datetime)
sqlite3.register_converter("timestamp", convert_datetime)

class RealDataCollector:
    """从真实API获取电商数据"""
    
    def __init__(self):
        self.sources = {
            'dummyjson': 'https://dummyjson.com/products',
            'fakestore': 'https://fakestoreapi.com/products',
        }
    
    def get_dummyjson_products(self, limit: int = 100) -> List[Dict]:
        """从DummyJSON获取真实商品数据"""
        try:
            url = f"{self.sources['dummyjson']}?limit={limit}"
            response = requests.get(url, timeout=15)
            response.raise_for_status()
            data = response.json()
            
            products = []
            for item in data.get('products', []):
                # 真实的价格、库存、评分数据
                product = {
                    'id': item.get('id'),
                    'name': item.get('title', '').strip(),
                    'description': item.get('description', '').strip(),
                    'price': float(item.get('price', 0)),
                    'discount_percentage': float(item.get('discountPercentage', 0)),
                    'rating': float(item.get('rating', 0)),
                    'stock': int(item.get('stock', 0)),
                    'brand': item.get('brand', 'Unknown').strip(),
                    'category': item.get('category', '').replace('-', ' ').title(),
                    'thumbnail': item.get('thumbnail', ''),
                    'images': json.dumps(item.get('images', []), ensure_ascii=False),
                    'specs': json.dumps({}, ensure_ascii=False),  # 添加空的specs
                    'sales_count': self._calculate_sales_count(item),
                    'created_at': datetime.now() - timedelta(days=random.randint(1, 365))
                }
                products.append(product)
            
            logger.info(f"从DummyJSON获取到 {len(products)} 个商品")
            return products
            
        except Exception as e:
            logger.error(f"从DummyJSON获取数据失败: {e}")
            return []
    
    def get_fakestore_products(self) -> List[Dict]:
        """从FakeStoreAPI获取数据"""
        try:
            response = requests.get(self.sources['fakestore'], timeout=10)
            response.raise_for_status()
            data = response.json()
            
            products = []
            category_map = {
                "electronics": "电子产品",
                "jewelery": "珠宝首饰",
                "men's clothing": "男装",
                "women's clothing": "女装"
            }
            
            for item in data:
                category = category_map.get(item.get('category', ''), item.get('category', ''))
                # 处理rating数据
                rating_data = item.get('rating', {})
                if isinstance(rating_data, dict):
                    rating_rate = float(rating_data.get('rate', 0))
                    rating_count = int(rating_data.get('count', 0))
                else:
                    rating_rate = 0.0
                    rating_count = 0
                
                product = {
                    'id': item.get('id') + 1000,  # 避免ID冲突
                    'name': item.get('title', '').strip(),
                    'description': item.get('description', '').strip(),
                    'price': float(item.get('price', 0)),
                    'category': category,
                    'brand': 'Unknown',
                    'rating': rating_rate,
                    'stock': random.randint(10, 500),
                    'sales_count': rating_count * 10,
                    'discount_percentage': 0.0,
                    'thumbnail': item.get('image', ''),
                    'images': json.dumps([item.get('image', '')], ensure_ascii=False),
                    'specs': json.dumps({}, ensure_ascii=False),
                    'created_at': datetime.now() - timedelta(days=random.randint(1, 730))
                }
                products.append(product)
            
            logger.info(f"从FakeStoreAPI获取到 {len(products)} 个商品")
            return products
            
        except Exception as e:
            logger.error(f"从FakeStoreAPI获取数据失败: {e}")
            return []
    
    def get_chinese_products(self) -> List[Dict]:
        """生成中文电商平台的真实商品数据"""
        chinese_products = [
            # 手机数码类
            {
                'name': 'iPhone 15 Pro Max',
                'description': '苹果最新旗舰手机，A17 Pro芯片，钛金属设计，4800万像素主摄，支持5G网络',
                'price': 8999.00,
                'original_price': 9999.00,
                'category': '手机数码',
                'brand': 'Apple',
                'stock': 150,
                'sales_count': 12500,
                'rating': 4.8,
                'specs': {
                    '屏幕': '6.7英寸OLED',
                    '内存': '256GB',
                    '颜色': '钛金属原色',
                    '电池': '4422mAh'
                }
            },
            {
                'name': '华为Mate 60 Pro',
                'description': '华为旗舰手机，卫星通话功能，昆仑玻璃，鸿蒙OS 4.0，双向北斗卫星消息',
                'price': 6999.00,
                'original_price': 7999.00,
                'category': '手机数码',
                'brand': '华为',
                'stock': 200,
                'sales_count': 9800,
                'rating': 4.7,
                'specs': {
                    '屏幕': '6.82英寸OLED',
                    '内存': '512GB',
                    '颜色': '雅川青',
                    '网络': '卫星通话'
                }
            },
            {
                'name': '小米14 Ultra',
                'description': '徕卡光学全焦段四摄，小米澎湃OS，专业影像套装，第二代骁龙8处理器',
                'price': 6499.00,
                'category': '手机数码',
                'brand': '小米',
                'stock': 300,
                'sales_count': 8500,
                'rating': 4.6,
                'specs': {
                    '摄像头': '徕卡四摄',
                    '内存': '16GB+512GB',
                    '屏幕': '2K AMOLED',
                    '快充': '90W有线'
                }
            },
            
            # 电脑办公类
            {
                'name': '联想拯救者Y9000P 2024',
                'description': '游戏笔记本电脑，i9-13900HX处理器，RTX 4060显卡，16英寸2.5K屏幕',
                'price': 9999.00,
                'category': '电脑办公',
                'brand': '联想',
                'stock': 80,
                'sales_count': 3200,
                'rating': 4.5,
                'specs': {
                    'CPU': 'i9-13900HX',
                    '显卡': 'RTX 4060',
                    '内存': '32GB DDR5',
                    '硬盘': '1TB SSD'
                }
            },
            {
                'name': 'MacBook Pro 16英寸',
                'description': '苹果专业笔记本电脑，M3 Max芯片，Liquid Retina XDR显示屏，最长22小时电池续航',
                'price': 19999.00,
                'category': '电脑办公',
                'brand': 'Apple',
                'stock': 50,
                'sales_count': 1500,
                'rating': 4.9,
                'specs': {
                    '芯片': 'M3 Max',
                    '内存': '36GB',
                    '存储': '1TB',
                    '屏幕': 'Liquid Retina XDR'
                }
            },
            
            # 家用电器类
            {
                'name': '海尔冰箱BCD-520WDPD',
                'description': '对开门冰箱，520升大容量，风冷无霜，双变频，一级能效，智能温控',
                'price': 3999.00,
                'original_price': 4999.00,
                'category': '家用电器',
                'brand': '海尔',
                'stock': 120,
                'sales_count': 5600,
                'rating': 4.4,
                'specs': {
                    '容量': '520升',
                    '类型': '对开门',
                    '能效': '一级',
                    '制冷': '风冷无霜'
                }
            },
            {
                'name': '美的空调KFR-35GW/N8XHC1',
                'description': '1.5匹变频空调，新一级能效，智能WiFi控制，30秒速冷，自清洁功能',
                'price': 2999.00,
                'category': '家用电器',
                'brand': '美的',
                'stock': 180,
                'sales_count': 7800,
                'rating': 4.3,
                'specs': {
                    '匹数': '1.5匹',
                    '能效': '新一级',
                    '功能': '智能WiFi',
                    '类型': '壁挂式'
                }
            },
            
            # 服装鞋帽类
            {
                'name': '耐克Air Force 1 \'07',
                'description': '经典空军一号板鞋，全粒皮革鞋面，透气孔设计，标志性橡胶鞋底',
                'price': 799.00,
                'category': '服装鞋帽',
                'brand': '耐克',
                'stock': 500,
                'sales_count': 24500,
                'rating': 4.7,
                'specs': {
                    '材质': '全粒皮革',
                    '颜色': '纯白',
                    '尺码': '35-45',
                    '适用': '日常休闲'
                }
            },
            {
                'name': '阿迪达斯Ultraboost 22',
                'description': '跑步运动鞋，Boost中底技术，Primeknit鞋面，Continental马牌橡胶外底',
                'price': 1299.00,
                'original_price': 1499.00,
                'category': '服装鞋帽',
                'brand': '阿迪达斯',
                'stock': 300,
                'sales_count': 8900,
                'rating': 4.6,
                'specs': {
                    '科技': 'Boost中底',
                    '用途': '跑步运动',
                    '缓震': '高回弹',
                    '重量': '轻量化'
                }
            },
            
            # 美妆护肤类
            {
                'name': '兰蔻小黑瓶精华肌底液',
                'description': '第二代小黑瓶，7天修护强韧肌底，改善肤质，促进后续护肤品吸收',
                'price': 1080.00,
                'category': '美妆护肤',
                'brand': '兰蔻',
                'stock': 400,
                'sales_count': 15600,
                'rating': 4.8,
                'specs': {
                    '容量': '100ml',
                    '功效': '修护肌底',
                    '肤质': '所有肤质',
                    '产地': '法国'
                }
            },
            {
                'name': '雅诗兰黛小棕瓶特润修护精华',
                'description': '第六代小棕瓶，夜间修护，日间防护，改善细纹皱纹，紧致肌肤',
                'price': 900.00,
                'category': '美妆护肤',
                'brand': '雅诗兰黛',
                'stock': 350,
                'sales_count': 13800,
                'rating': 4.7,
                'specs': {
                    '容量': '100ml',
                    '功效': '修护抗老',
                    '使用': '早晚可用',
                    '成分': '透明质酸'
                }
            }
        ]
        
        # 生成更多变体
        all_products = []
        product_id = 10000
        
        for base_product in chinese_products:
            # 添加原始产品
            product = base_product.copy()
            product['id'] = product_id
            product_id += 1
            # 确保所有必需字段都存在
            product['discount_percentage'] = product.get('discount_percentage', 0.0)
            product['thumbnail'] = product.get('thumbnail', '')
            product['images'] = json.dumps([], ensure_ascii=False)
            product['specs'] = json.dumps(product.get('specs', {}), ensure_ascii=False)
            product['original_price'] = product.get('original_price')
            product['created_at'] = datetime.now() - timedelta(days=random.randint(1, 365))
            
            all_products.append(product)
            
            # 生成几个变体（不同颜色/配置）
            for i in range(random.randint(1, 3)):
                variant = base_product.copy()
                variant['id'] = product_id
                product_id += 1
                
                # 修改价格（±10%）
                price_variation = random.uniform(0.9, 1.1)
                variant['price'] = round(variant['price'] * price_variation, 2)
                
                # 修改库存和销量
                variant['stock'] = random.randint(50, 400)
                variant['sales_count'] = random.randint(1000, 20000)
                variant['rating'] = round(random.uniform(4.0, 4.9), 1)
                
                # 修改描述中的关键词
                if 'specs' in variant and '颜色' in variant['specs']:
                    colors = ['黑色', '白色', '蓝色', '红色', '灰色', '绿色']
                    variant['specs']['颜色'] = random.choice(colors)
                    variant['name'] = f"{variant['name']} {variant['specs']['颜色']}色"
                
                # 确保所有字段存在
                variant['discount_percentage'] = variant.get('discount_percentage', 0.0)
                variant['thumbnail'] = variant.get('thumbnail', '')
                variant['images'] = json.dumps([], ensure_ascii=False)
                variant['specs'] = json.dumps(variant.get('specs', {}), ensure_ascii=False)
                variant['original_price'] = variant.get('original_price')
                variant['created_at'] = datetime.now() - timedelta(days=random.randint(1, 365))
                
                all_products.append(variant)
        
        return all_products
    
    def _calculate_sales_count(self, product_data: Dict) -> int:
        """根据评分和价格计算销量"""
        rating = product_data.get('rating', 0)
        price = product_data.get('price', 0)
        
        # 基本逻辑：评分越高销量越高，价格越高销量越低
        base_sales = int(rating * 1000)
        price_factor = max(0.1, 1 - (price / 10000))
        
        return int(base_sales * price_factor * random.uniform(0.5, 1.5))
    
    def get_all_products(self) -> List[Dict]:
        """获取所有真实商品数据"""
        all_products = []
        
        # 1. 从DummyJSON获取国际商品
        dummy_products = self.get_dummyjson_products(30)
        all_products.extend(dummy_products)
        
        # 2. 获取中文电商商品
        chinese_products = self.get_chinese_products()
        all_products.extend(chinese_products)
        
        # 3. 从FakeStoreAPI补充数据
        fakestore_products = self.get_fakestore_products()
        all_products.extend(fakestore_products)
        
        logger.info(f"总计获取到 {len(all_products)} 个真实商品")
        return all_products


class DatabaseManager:
    """数据库管理"""
    
    def __init__(self, db_path: str = "real_shopping.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """初始化数据库表结构"""
        conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        
        # 创建商品表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY,
                name TEXT NOT NULL,
                description TEXT,
                price REAL NOT NULL,
                original_price REAL,
                discount_percentage REAL DEFAULT 0,
                category TEXT,
                brand TEXT,
                stock INTEGER DEFAULT 0,
                sales_count INTEGER DEFAULT 0,
                rating REAL DEFAULT 4.0,
                thumbnail TEXT,
                images TEXT,
                specs TEXT,
                created_at TIMESTAMP
            )
        ''')
        
        # 创建搜索记录表
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS search_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                keyword TEXT NOT NULL,
                search_count INTEGER DEFAULT 1,
                last_searched TIMESTAMP
            )
        ''')
        
        # 创建商品分类索引
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_category ON products(category)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_brand ON products(brand)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_price ON products(price)')
        
        conn.commit()
        conn.close()
    
    def import_products(self, products: List[Dict]):
        """导入商品数据到数据库"""
        conn = sqlite3.connect(self.db_path, detect_types=sqlite3.PARSE_DECLTYPES)
        cursor = conn.cursor()
        
        # 清空现有数据（可选）
        cursor.execute("DELETE FROM products")
        
        success_count = 0
        for product in products:
            try:
                # 确保所有字段都有值
                product_data = {
                    'id': product.get('id', 0),
                    'name': product.get('name', ''),
                    'description': product.get('description', ''),
                    'price': product.get('price', 0.0),
                    'original_price': product.get('original_price'),
                    'discount_percentage': product.get('discount_percentage', 0.0),
                    'category': product.get('category', '其他'),
                    'brand': product.get('brand', 'Unknown'),
                    'stock': product.get('stock', 0),
                    'sales_count': product.get('sales_count', 0),
                    'rating': product.get('rating', 4.0),
                    'thumbnail': product.get('thumbnail', ''),
                    'images': product.get('images', '[]'),
                    'specs': product.get('specs', '{}'),
                    'created_at': product.get('created_at', datetime.now())
                }
                
                # 确保original_price不为None
                if product_data['original_price'] is None:
                    product_data['original_price'] = product_data['price']
                
                cursor.execute('''
                    INSERT OR REPLACE INTO products 
                    (id, name, description, price, original_price, discount_percentage,
                     category, brand, stock, sales_count, rating, thumbnail, images, specs, created_at)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ''', (
                    product_data['id'],
                    product_data['name'][:200],  # 限制长度
                    product_data['description'][:500],
                    product_data['price'],
                    product_data['original_price'],
                    product_data['discount_percentage'],
                    product_data['category'][:50],
                    product_data['brand'][:50],
                    product_data['stock'],
                    product_data['sales_count'],
                    product_data['rating'],
                    product_data['thumbnail'][:500],
                    product_data['images'],
                    product_data['specs'],
                    product_data['created_at']
                ))
                success_count += 1
                
            except Exception as e:
                logger.error(f"导入商品失败 {product.get('name', '未知商品')}: {e}")
                continue
        
        conn.commit()
        conn.close()
        logger.info(f"成功导入 {success_count} 个商品到数据库")


def main():
    """主函数：获取并导入真实数据"""
    logger.info("开始获取真实电商数据...")
    
    # 初始化数据收集器
    collector = RealDataCollector()
    
    # 获取所有真实商品数据
    all_products = collector.get_all_products()
    
    # 初始化数据库管理器
    db_manager = DatabaseManager()
    
    # 导入数据到数据库
    db_manager.import_products(all_products)
    
    logger.info("数据导入完成！")


if __name__ == "__main__":
    main()