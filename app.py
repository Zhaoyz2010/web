from flask import Flask, render_template, request, jsonify, send_from_directory
import sqlite3
import json
from datetime import datetime
import os

app = Flask(__name__)
app.config['DATABASE'] = 'real_shopping.db'
app.config['TEMPLATES_AUTO_RELOAD'] = True

def get_db_connection():
    """获取数据库连接"""
    conn = sqlite3.connect(app.config['DATABASE'])
    conn.row_factory = sqlite3.Row
    return conn

def init_app():
    """初始化应用"""
    if not os.path.exists(app.config['DATABASE']):
        print("数据库不存在，请先运行 data_importer.py 导入真实数据")
        return False
    
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM products")
    count = cursor.fetchone()[0]
    conn.close()
    
    if count == 0:
        print("数据库中没有商品数据")
        return False
    
    print(f"数据库加载成功，共有 {count} 个商品")
    return True

def get_categories():
    """获取所有分类"""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT category FROM products WHERE category IS NOT NULL ORDER BY category")
    categories = [row['category'] for row in cursor.fetchall()]
    conn.close()
    return categories

def format_product(product):
    """格式化商品数据，处理datetime对象"""
    product_dict = dict(product)
    
    # 处理datetime字段
    if 'created_at' in product_dict and isinstance(product_dict['created_at'], datetime):
        product_dict['created_at'] = product_dict['created_at'].strftime('%Y-%m-%d %H:%M:%S')
    
    # 处理specs字段
    if product_dict.get('specs'):
        try:
            product_dict['specs'] = json.loads(product_dict['specs'])
        except:
            product_dict['specs'] = {}
    
    # 处理images字段
    if product_dict.get('images'):
        try:
            product_dict['images'] = json.loads(product_dict['images'])
        except:
            product_dict['images'] = []
    
    return product_dict

@app.route('/')
def index():
    """首页"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    cursor.execute("SELECT keyword FROM search_logs ORDER BY search_count DESC LIMIT 10")
    hot_searches = [row['keyword'] for row in cursor.fetchall()]
    
    cursor.execute("SELECT * FROM products ORDER BY sales_count DESC LIMIT 12")
    recommended_products = [format_product(row) for row in cursor.fetchall()]
    
    conn.close()
    
    categories = get_categories()
    
    return render_template('index.html',
                         categories=categories,
                         hot_searches=hot_searches,
                         recommended_products=recommended_products,
                         query='')

@app.route('/search', methods=['GET'])
def search():
    """搜索商品"""
    try:
        query = request.args.get('q', '').strip()
        category = request.args.get('category', '')
        min_price = request.args.get('min_price', '')
        max_price = request.args.get('max_price', '')
        sort_by = request.args.get('sort_by', 'relevance')
        page = request.args.get('page', 1, type=int)
        per_page = 20
        
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 记录搜索关键词
        if query:
            cursor.execute('''
                INSERT OR REPLACE INTO search_logs (keyword, search_count, last_searched)
                VALUES (?, COALESCE((SELECT search_count FROM search_logs WHERE keyword = ?), 0) + 1, ?)
            ''', (query, query, datetime.now()))
            conn.commit()
        
        # 构建查询
        sql = "SELECT * FROM products WHERE 1=1"
        params = []
        
        if query:
            sql += " AND (name LIKE ? OR description LIKE ?)"
            search_term = f"%{query}%"
            params.extend([search_term, search_term])
        
        if category:
            sql += " AND category = ?"
            params.append(category)
        
        if min_price:
            sql += " AND price >= ?"
            params.append(float(min_price))
        if max_price:
            sql += " AND price <= ?"
            params.append(float(max_price))
        
        # 获取总数
        count_sql = f"SELECT COUNT(*) as total FROM ({sql.replace('SELECT *', 'SELECT 1', 1)})"
        cursor.execute(count_sql, params)
        total = cursor.fetchone()[0]
        
        # 排序
        sort_options = {
            'relevance': 'sales_count DESC',
            'price_asc': 'price ASC',
            'price_desc': 'price DESC',
            'newest': 'id DESC'
        }
        order_by = sort_options.get(sort_by, 'sales_count DESC')
        sql += f" ORDER BY {order_by}"
        
        # 分页
        offset = (page - 1) * per_page
        sql += " LIMIT ? OFFSET ?"
        params.extend([per_page, offset])
        
        # 执行查询
        cursor.execute(sql, params)
        products = [format_product(row) for row in cursor.fetchall()]
        
        # 获取品牌列表
        cursor.execute("SELECT DISTINCT brand FROM products WHERE brand IS NOT NULL ORDER BY brand")
        brands = [row['brand'] for row in cursor.fetchall()]
        
        cursor.execute("SELECT keyword FROM search_logs ORDER BY search_count DESC LIMIT 10")
        hot_searches = [row['keyword'] for row in cursor.fetchall()]
        
        conn.close()
        
        categories = get_categories()
        total_pages = (total + per_page - 1) // per_page
        
        return render_template('index.html',
                             products=products,
                             query=query,
                             categories=categories,
                             brands=brands,
                             hot_searches=hot_searches,
                             category=category,
                             min_price=min_price,
                             max_price=max_price,
                             sort_by=sort_by,
                             page=page,
                             per_page=per_page,
                             total=total,
                             total_pages=total_pages)
        
    except Exception as e:
        print(f"搜索出错: {e}")
        import traceback
        traceback.print_exc()
        categories = get_categories()
        return render_template('index.html', 
                             error=str(e), 
                             categories=categories,
                             products=[],
                             total=0)

@app.route('/api/autocomplete')
def autocomplete():
    """自动补全API"""
    query = request.args.get('q', '').strip()
    if len(query) < 2:
        return jsonify([])
    
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        cursor.execute('''
            SELECT DISTINCT name FROM products 
            WHERE name LIKE ? 
            LIMIT 5
        ''', (f'{query}%',))
        
        suggestions = [row['name'] for row in cursor.fetchall()]
        conn.close()
        
        return jsonify(suggestions)
        
    except Exception as e:
        print(f"自动补全出错: {e}")
        return jsonify([])

@app.route('/product/<int:product_id>')
def product_detail(product_id):
    """商品详情页"""
    try:
        conn = get_db_connection()
        cursor = conn.cursor()
        
        # 获取商品详情
        cursor.execute("SELECT * FROM products WHERE id = ?", (product_id,))
        product_row = cursor.fetchone()
        
        if not product_row:
            return "商品不存在", 404
        
        # 格式化商品数据
        product = format_product(product_row)
        
        # 获取相关商品
        if product.get('category'):
            cursor.execute('''
                SELECT * FROM products 
                WHERE category = ? AND id != ?
                ORDER BY sales_count DESC 
                LIMIT 4
            ''', (product['category'], product_id))
            related_products = [format_product(row) for row in cursor.fetchall()]
        else:
            related_products = []
        
        # 获取同品牌商品
        if product.get('brand'):
            cursor.execute('''
                SELECT * FROM products 
                WHERE brand = ? AND id != ?
                ORDER BY sales_count DESC 
                LIMIT 4
            ''', (product['brand'], product_id))
            brand_products = [format_product(row) for row in cursor.fetchall()]
        else:
            brand_products = []
        
        conn.close()
        
        return render_template('product_detail.html',
                             product=product,
                             related_products=related_products,
                             brand_products=brand_products)
        
    except Exception as e:
        print(f"商品详情出错: {e}")
        import traceback
        traceback.print_exc()
        return "系统错误", 500

if __name__ == '__main__':
    if init_app():
        print("启动商品搜索网站...")
        print("访问地址: http://localhost:5000")
        app.run(debug=True, port=5000)
    else:
        print("启动失败，请检查数据库")