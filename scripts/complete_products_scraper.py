#!/usr/bin/env python3
"""
SCRAPER COMPLETO DE PRODUCTOS COLOMBINA
======================================
Basado en el análisis que encontró 622+ productos reales
Usa Selenium para manejar carga dinámica
"""

import time
import json
import csv
import re
import pandas as pd
from datetime import datetime
from pathlib import Path
import logging
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager

# Configuración de logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('complete_scraping.log', encoding='utf-8')
    ]
)
logger = logging.getLogger(__name__)

class CompleteProductsScraper:
    def __init__(self):
        self.base_url = "https://colombina.com/co-es/product"
        self.driver = None
        self.products = []
        
        # Categorías y cantidades reales encontradas
        self.expected_products = {
            'Café': 1,
            'Chocolatería': 39,
            'Dulces': 155,
            'Enlatados de Pescado': 44,
            'Galletas': 134,
            'Helados': 67,
            'Salsas y Aderezos': 128,
            'Snacks': 9,
            'Temporada': 45
        }
        
        self.total_expected = sum(self.expected_products.values())
        
        # Crear directorio de salida
        self.output_dir = Path("complete_products_extraction")
        self.output_dir.mkdir(exist_ok=True)
        
        logger.info(f"Productos esperados: {self.total_expected}")
    
    def setup_driver(self):
        """Configurar el driver de Selenium"""
        logger.info("Configurando Chrome driver...")
        
        chrome_options = Options()
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("--disable-gpu")
        chrome_options.add_argument("--window-size=1920,1080")
        # chrome_options.add_argument("--headless")  # Descomentrar para modo headless
        
        # Headers para evitar detección
        chrome_options.add_argument("--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")
        
        try:
            service = Service(ChromeDriverManager().install())
            self.driver = webdriver.Chrome(service=service, options=chrome_options)
            logger.info("Driver configurado exitosamente")
            return True
        except Exception as e:
            logger.error(f"Error configurando driver: {e}")
            return False
    
    def load_all_products(self):
        """Cargar todos los productos usando la página principal"""
        logger.info("Cargando página principal de productos...")
        
        try:
            self.driver.get(self.base_url)
            
            # Esperar a que la página cargue
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            logger.info("Página cargada, buscando botón 'Ver productos'...")
            
            # Buscar y hacer click en "Ver productos" si existe
            try:
                ver_productos_btn = WebDriverWait(self.driver, 10).until(
                    EC.element_to_be_clickable((By.CLASS_NAME, "btn-view-more"))
                )
                self.driver.execute_script("arguments[0].click();", ver_productos_btn)
                logger.info("Click en 'Ver productos' exitoso")
                
                # Esperar a que carguen más productos
                time.sleep(3)
                
            except TimeoutException:
                logger.info("No se encontró botón 'Ver productos', continuando...")
            
            # Scroll para activar carga lazy loading si existe
            self.scroll_to_load_all()
            
            # Contar productos iniciales
            initial_products = self.count_visible_products()
            logger.info(f"Productos visibles inicialmente: {initial_products}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error cargando productos: {e}")
            return False
    
    def scroll_to_load_all(self):
        """Hacer scroll para activar lazy loading"""
        logger.info("Haciendo scroll para cargar todos los productos...")
        
        last_height = self.driver.execute_script("return document.body.scrollHeight")
        
        while True:
            # Scroll hacia abajo
            self.driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            # Esperar que cargue el contenido
            time.sleep(2)
            
            # Calcular nueva altura
            new_height = self.driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                break
                
            last_height = new_height
        
        logger.info("Scroll completado")
    
    def count_visible_products(self):
        """Contar productos visibles en la página"""
        selectors = [
            '[class*="product-"]',
            '[class*="product"]',
            '.product-item',
            '.catalog-item',
            '[data-product]'
        ]
        
        max_count = 0
        for selector in selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                max_count = max(max_count, len(elements))
            except:
                continue
        
        return max_count
    
    def scrape_by_categories(self):
        """Scraper por categorías usando filtros de la página"""
        logger.info("Iniciando scraping por categorías...")
        
        category_urls = {
            'Café': '/co-es/product/category/cafe',
            'Chocolatería': '/co-es/product/category/chocolateria', 
            'Dulces': '/co-es/product/category/dulceria',
            'Enlatados de Pescado': '/co-es/product/category/enlatados-de-pescado',
            'Galletas': '/co-es/product/category/galleteria',
            'Helados': '/co-es/product/category/helados',
            'Salsas y Aderezos': '/co-es/product/category/salsas-y-conservas',
            'Snacks': '/co-es/product/category/snacks',
            'Temporada': '/co-es/product/category/temporada'
        }
        
        all_products = []
        
        for category, url_path in category_urls.items():
            logger.info(f"Procesando categoría: {category}")
            expected_count = self.expected_products.get(category, 0)
            logger.info(f"Productos esperados: {expected_count}")
            
            category_url = f"https://colombina.com{url_path}"
            category_products = self.scrape_category_page(category_url, category)
            
            logger.info(f"Productos extraídos de {category}: {len(category_products)}")
            all_products.extend(category_products)
            
            # Pausa entre categorías
            time.sleep(2)
        
        self.products = all_products
        return all_products
    
    def scrape_category_page(self, url, category_name):
        """Scraper una página de categoría específica"""
        try:
            logger.info(f"Accediendo a: {url}")
            self.driver.get(url)
            
            # Esperar carga
            WebDriverWait(self.driver, 15).until(
                EC.presence_of_element_located((By.TAG_NAME, "body"))
            )
            
            # Scroll para cargar todo
            self.scroll_to_load_all()
            
            # Buscar productos usando múltiples selectores
            products = self.extract_products_from_page(category_name)
            
            return products
            
        except Exception as e:
            logger.error(f"Error en categoría {category_name}: {e}")
            return []
    
    def extract_products_from_page(self, category_name):
        """Extraer productos de la página actual"""
        products = []
        
        # Múltiples selectores para encontrar productos
        product_selectors = [
            '[class*="product-item"]',
            '[class*="product"]',
            '.item',
            '.card',
            '[data-product]'
        ]
        
        product_elements = []
        
        for selector in product_selectors:
            try:
                elements = self.driver.find_elements(By.CSS_SELECTOR, selector)
                if elements:
                    product_elements = elements
                    logger.info(f"Usando selector '{selector}': {len(elements)} elementos")
                    break
            except:
                continue
        
        if not product_elements:
            logger.warning(f"No se encontraron productos en {category_name}")
            return []
        
        logger.info(f"Extrayendo datos de {len(product_elements)} productos...")
        
        for i, element in enumerate(product_elements, 1):
            try:
                product = self.extract_product_data(element, category_name)
                if product and product.get('nombre'):  # Solo productos válidos
                    products.append(product)
                    
                if i % 10 == 0:
                    logger.info(f"Procesados {i}/{len(product_elements)} productos")
                    
            except Exception as e:
                logger.error(f"Error extrayendo producto {i}: {e}")
                continue
        
        return products
    
    def extract_product_data(self, element, category_name):
        """Extraer datos específicos de un producto"""
        product = {
            'nombre': '',
            'id_producto': '',
            'marca': '',
            'categoria': category_name,
            'linea': '',
            'descripcion': '',
            'peso': '',
            'url_producto': '',
            'imagen_url': '',
            'precio': '',
            'disponible': True,
            'fecha_extraccion': datetime.now().isoformat()
        }
        
        try:
            # 1. Nombre del producto
            name_selectors = [
                'h1', 'h2', 'h3', 'h4',
                '.title', '.name', '.product-name', '.product-title',
                '[class*="title"]', '[class*="name"]'
            ]
            
            for selector in name_selectors:
                try:
                    name_elem = element.find_element(By.CSS_SELECTOR, selector)
                    if name_elem and name_elem.text.strip():
                        product['nombre'] = name_elem.text.strip()
                        break
                except:
                    continue
            
            # 2. URL del producto
            try:
                link_elem = element.find_element(By.TAG_NAME, 'a')
                if link_elem:
                    href = link_elem.get_attribute('href')
                    if href:
                        product['url_producto'] = href
            except:
                pass
            
            # 3. Imagen del producto
            try:
                img_elem = element.find_element(By.TAG_NAME, 'img')
                if img_elem:
                    src = img_elem.get_attribute('src') or img_elem.get_attribute('data-src')
                    if src:
                        product['imagen_url'] = src
            except:
                pass
            
            # 4. Descripción/Peso
            desc_selectors = [
                '.description', '.desc', '.product-desc', '.weight',
                '[class*="description"]', '[class*="peso"]', '[class*="weight"]'
            ]
            
            for selector in desc_selectors:
                try:
                    desc_elem = element.find_element(By.CSS_SELECTOR, selector)
                    if desc_elem and desc_elem.text.strip():
                        desc_text = desc_elem.text.strip()
                        product['descripcion'] = desc_text
                        
                        # Extraer peso si está en la descripción
                        peso_match = re.search(r'(\d+(?:\.\d+)?)\s*(g|kg|ml|l|gr|gramos?|litros?)', desc_text, re.IGNORECASE)
                        if peso_match:
                            product['peso'] = peso_match.group()
                        break
                except:
                    continue
            
            # 5. ID del producto (desde URL o atributos)
            try:
                # Buscar ID en atributos data-*
                for attr in ['data-id', 'data-product-id', 'id']:
                    attr_value = element.get_attribute(attr)
                    if attr_value:
                        product['id_producto'] = attr_value
                        break
                
                # Si no se encuentra, extraer de URL
                if not product['id_producto'] and product['url_producto']:
                    import re
                    id_match = re.search(r'/(\d+)/?$', product['url_producto'])
                    if id_match:
                        product['id_producto'] = id_match.group(1)
            except:
                pass
            
            # 6. Marca (extraer de nombre o URL)
            if product['url_producto']:
                try:
                    if '/brand/' in product['url_producto']:
                        brand_match = re.search(r'/brand/([^/]+)', product['url_producto'])
                        if brand_match:
                            brand_slug = brand_match.group(1)
                            product['marca'] = brand_slug.replace('-', ' ').title()
                except:
                    pass
            
            # 7. Precio
            price_selectors = [
                '.price', '.precio', '[class*="price"]', '[class*="precio"]'
            ]
            
            for selector in price_selectors:
                try:
                    price_elem = element.find_element(By.CSS_SELECTOR, selector)
                    if price_elem and price_elem.text.strip():
                        price_text = price_elem.text.strip()
                        if '$' in price_text or 'cop' in price_text.lower():
                            product['precio'] = price_text
                            break
                except:
                    continue
            
            return product
            
        except Exception as e:
            logger.error(f"Error extrayendo datos del producto: {e}")
            return None
    
    def save_products_to_files(self):
        """Guardar productos en múltiples formatos"""
        if not self.products:
            logger.warning("No hay productos para guardar")
            return
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        # 1. CSV principal
        csv_file = self.output_dir / f"colombina_productos_completos_{timestamp}.csv"
        
        df = pd.DataFrame(self.products)
        df.to_csv(csv_file, index=False, encoding='utf-8')
        
        logger.info(f"CSV guardado: {csv_file}")
        logger.info(f"Total productos: {len(df)}")
        
        # 2. Excel con análisis
        excel_file = self.output_dir / f"colombina_productos_completos_{timestamp}.xlsx"
        
        with pd.ExcelWriter(excel_file, engine='openpyxl') as writer:
            # Hoja principal
            df.to_excel(writer, sheet_name='Todos_Productos', index=False)
            
            # Análisis por categoría
            category_analysis = df['categoria'].value_counts().reset_index()
            category_analysis.columns = ['Categoria', 'Cantidad']
            category_analysis.to_excel(writer, sheet_name='Por_Categoria', index=False)
            
            # Análisis por marca
            brand_analysis = df[df['marca'] != '']['marca'].value_counts().reset_index()
            brand_analysis.columns = ['Marca', 'Cantidad']
            brand_analysis.to_excel(writer, sheet_name='Por_Marca', index=False)
            
            # Productos con más datos
            complete_products = df[
                (df['descripcion'] != '') & 
                (df['marca'] != '') & 
                (df['url_producto'] != '')
            ]
            complete_products.to_excel(writer, sheet_name='Productos_Completos', index=False)
        
        logger.info(f"Excel guardado: {excel_file}")
        
        # 3. JSON completo
        json_file = self.output_dir / f"colombina_productos_completos_{timestamp}.json"
        
        with open(json_file, 'w', encoding='utf-8') as f:
            json.dump(self.products, f, indent=2, ensure_ascii=False, default=str)
        
        logger.info(f"JSON guardado: {json_file}")
        
        # 4. Reporte final
        self.generate_final_report(timestamp)
    
    def generate_final_report(self, timestamp):
        """Generar reporte final"""
        df = pd.DataFrame(self.products)
        
        report = f"""# REPORTE COMPLETO - SCRAPING PRODUCTOS COLOMBINA

## Resumen General
- **Fecha de extracción:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **Total productos extraídos:** {len(self.products)}
- **Productos esperados:** {self.total_expected}
- **Tasa de éxito:** {(len(self.products) / max(self.total_expected, 1) * 100):.1f}%

## Productos por Categoría

"""
        
        category_counts = df['categoria'].value_counts()
        
        for category, count in category_counts.items():
            expected = self.expected_products.get(category, 0)
            percentage = (count / max(expected, 1) * 100) if expected > 0 else 100
            report += f"- **{category}:** {count}/{expected} productos ({percentage:.1f}%)\n"
        
        report += f"""
## Calidad de los Datos

- **Productos con nombre:** {len(df[df['nombre'] != ''])}
- **Productos con descripción:** {len(df[df['descripcion'] != ''])}
- **Productos con marca:** {len(df[df['marca'] != ''])}
- **Productos con URL:** {len(df[df['url_producto'] != ''])}
- **Productos con imagen:** {len(df[df['imagen_url'] != ''])}
- **Productos con peso:** {len(df[df['peso'] != ''])}
- **Productos con ID:** {len(df[df['id_producto'] != ''])}

## Archivos Generados

- CSV: `colombina_productos_completos_{timestamp}.csv`
- Excel: `colombina_productos_completos_{timestamp}.xlsx`
- JSON: `colombina_productos_completos_{timestamp}.json`

---
*Generado por Complete Products Scraper*
"""
        
        report_file = self.output_dir / "reporte_final.md"
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"Reporte guardado: {report_file}")
    
    def run_complete_scraping(self):
        """Ejecutar scraping completo"""
        logger.info("INICIANDO SCRAPING COMPLETO DE PRODUCTOS COLOMBINA")
        logger.info("=" * 60)
        
        if not self.setup_driver():
            return False
        
        try:
            # Scraper por categorías
            products = self.scrape_by_categories()
            
            if products:
                logger.info(f"SCRAPING COMPLETADO: {len(products)} productos extraídos")
                
                # Guardar archivos
                self.save_products_to_files()
                
                # Mostrar resumen
                print(f"\nSCRAPING COMPLETADO EXITOSAMENTE!")
                print(f"Productos extraídos: {len(products)}")
                print(f"Productos esperados: {self.total_expected}")
                print(f"Archivos guardados en: {self.output_dir.absolute()}")
                
                return True
            else:
                logger.error("No se pudieron extraer productos")
                return False
                
        finally:
            if self.driver:
                self.driver.quit()
                logger.info("Driver cerrado")

def main():
    scraper = CompleteProductsScraper()
    scraper.run_complete_scraping()

if __name__ == "__main__":
    main()