#!/usr/bin/env python3
"""
Script para hacer scraping de los links de Colombina y generar archivos Markdown
Extrae texto limpio de cada página y lo organiza en archivos .md
Autor: Assistant
Fecha: 2025-01-13
"""

import requests
from bs4 import BeautifulSoup
import json
import os
import re
import time
from datetime import datetime
from urllib.parse import urlparse, quote
import logging
from pathlib import Path

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('scraping_to_markdown.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class ColombinaToMarkdown:
    def __init__(self, links_file="colombina_links_categorized.json"):
        self.links_file = links_file
        self.session = requests.Session()
        self.base_dir = "colombina_content"
        self.processed_urls = set()
        self.failed_urls = []
        
        # Headers para simular un navegador real
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1'
        }
        self.session.headers.update(self.headers)
        
        self.setup_directories()
    
    def setup_directories(self):
        """Crear estructura de directorios para organizar el contenido"""
        categories = [
            'productos', 'categorias', 'institucional', 
            'noticias', 'contacto', 'social', 'externos', 'otros'
        ]
        
        # Crear directorio base
        os.makedirs(self.base_dir, exist_ok=True)
        
        # Crear subdirectorios por categoría
        for category in categories:
            category_path = os.path.join(self.base_dir, category)
            os.makedirs(category_path, exist_ok=True)
        
        logger.info(f"Estructura de directorios creada en: {self.base_dir}")
    
    def load_links(self):
        """Cargar los links categorizados desde el archivo JSON"""
        try:
            with open(self.links_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            logger.info(f"Links cargados desde: {self.links_file}")
            logger.info(f"Total de links: {data.get('total_links', 0)}")
            
            return data['categories']
        
        except FileNotFoundError:
            logger.error(f"Archivo {self.links_file} no encontrado")
            raise
        except json.JSONDecodeError:
            logger.error(f"Error al decodificar JSON desde {self.links_file}")
            raise
    
    def clean_text(self, soup):
        """Extraer y limpiar texto de la página"""
        # Remover scripts, estilos, y otros elementos no deseados
        for element in soup(['script', 'style', 'nav', 'header', 'footer', 
                           'aside', 'iframe', 'noscript', 'meta', 'link']):
            element.decompose()
        
        # Buscar el contenido principal
        main_content = None
        
        # Intentar encontrar contenido principal por selectores comunes
        main_selectors = [
            'main', 'article', '[role="main"]', '.main-content', 
            '.content', '#content', '.post-content', '.entry-content'
        ]
        
        for selector in main_selectors:
            main_content = soup.select_one(selector)
            if main_content:
                break
        
        # Si no encontramos contenido principal, usar body
        if not main_content:
            main_content = soup.find('body')
        
        if not main_content:
            return "No se pudo extraer contenido de esta página."
        
        # Extraer texto limpio
        text = main_content.get_text(separator='\n', strip=True)
        
        # Limpiar texto
        text = self.post_process_text(text)
        
        return text
    
    def post_process_text(self, text):
        """Post-procesamiento del texto extraído"""
        if not text:
            return "Contenido vacío"
        
        # Dividir en líneas y limpiar cada una
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # Limpiar espacios extra
            line = re.sub(r'\s+', ' ', line.strip())
            
            # Saltar líneas muy cortas o que parecen navegación
            if len(line) < 3:
                continue
            
            # Saltar líneas que parecen menú de navegación
            nav_patterns = [
                r'^(Inicio|Home|Menú|Menu|Contacto|Contact)$',
                r'^(Facebook|Twitter|Instagram|LinkedIn)$',
                r'^(ES|EN|Español|English)$'
            ]
            
            if any(re.match(pattern, line, re.IGNORECASE) for pattern in nav_patterns):
                continue
            
            cleaned_lines.append(line)
        
        # Unir líneas y limpiar espacios múltiples
        result = '\n\n'.join(cleaned_lines)
        result = re.sub(r'\n\s*\n\s*\n', '\n\n', result)  # Máximo 2 líneas vacías
        
        return result.strip()
    
    def generate_filename(self, url, category):
        """Generar nombre de archivo seguro para el Markdown"""
        parsed = urlparse(url)
        
        # Usar el path de la URL para el nombre
        path = parsed.path.strip('/')
        if not path:
            path = parsed.netloc.replace('www.', '').replace('.', '_')
        
        # Limpiar caracteres especiales
        filename = re.sub(r'[^\w\-_/]', '_', path)
        filename = re.sub(r'_+', '_', filename)  # Múltiples guiones bajos a uno
        filename = filename.strip('_')
        
        # Si está vacío, usar hash de la URL
        if not filename:
            filename = f"page_{abs(hash(url)) % 10000}"
        
        # Agregar extensión
        filename += '.md'
        
        # Path completo
        full_path = os.path.join(self.base_dir, category, filename)
        
        # Si el archivo ya existe, agregar número
        counter = 1
        original_path = full_path
        while os.path.exists(full_path):
            name, ext = os.path.splitext(original_path)
            full_path = f"{name}_{counter}{ext}"
            counter += 1
        
        return full_path
    
    def create_markdown_header(self, url, title="", category=""):
        """Crear header YAML para el archivo Markdown"""
        header = "---\n"
        header += f"url: {url}\n"
        header += f"title: {title or 'Sin título'}\n"
        header += f"category: {category}\n"
        header += f"scraped_date: {datetime.now().isoformat()}\n"
        header += f"source: Colombina Web Scraping\n"
        header += "---\n\n"
        return header
    
    def extract_title(self, soup):
        """Extraer el título de la página"""
        # Intentar diferentes métodos para obtener el título
        title_candidates = []
        
        # Título de la página
        if soup.title:
            title_candidates.append(soup.title.get_text().strip())
        
        # H1 principal
        h1 = soup.find('h1')
        if h1:
            title_candidates.append(h1.get_text().strip())
        
        # Meta título
        meta_title = soup.find('meta', property='og:title')
        if meta_title:
            title_candidates.append(meta_title.get('content', '').strip())
        
        # Seleccionar el mejor título
        for title in title_candidates:
            if title and len(title) > 5:
                return title[:100]  # Limitar longitud
        
        return "Sin título"
    
    def scrape_url(self, url, category):
        """Hacer scraping de una URL específica"""
        if url in self.processed_urls:
            return False
        
        try:
            logger.info(f"Scraping: {url}")
            
            # Realizar petición
            response = self.session.get(url, timeout=15)
            response.raise_for_status()
            
            # Parsear HTML
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # Extraer título y contenido
            title = self.extract_title(soup)
            content = self.clean_text(soup)
            
            # Verificar que hay contenido útil
            if len(content.strip()) < 50:
                logger.warning(f"Contenido muy corto en {url}, saltando...")
                return False
            
            # Generar archivo Markdown
            filename = self.generate_filename(url, category)
            markdown_content = self.create_markdown_header(url, title, category)
            markdown_content += f"# {title}\n\n"
            markdown_content += content
            
            # Guardar archivo
            os.makedirs(os.path.dirname(filename), exist_ok=True)
            with open(filename, 'w', encoding='utf-8') as f:
                f.write(markdown_content)
            
            self.processed_urls.add(url)
            logger.info(f"✓ Guardado: {filename}")
            
            return True
            
        except requests.RequestException as e:
            logger.error(f"Error de red al acceder a {url}: {e}")
            self.failed_urls.append((url, str(e)))
            return False
        except Exception as e:
            logger.error(f"Error inesperado al procesar {url}: {e}")
            self.failed_urls.append((url, str(e)))
            return False
    
    def process_category(self, category, urls, max_urls=None):
        """Procesar todas las URLs de una categoría"""
        if not urls:
            logger.info(f"No hay URLs en la categoría: {category}")
            return
        
        logger.info(f"Procesando categoría: {category} ({len(urls)} URLs)")
        
        # Limitar número de URLs si se especifica
        if max_urls:
            urls = urls[:max_urls]
        
        successful = 0
        
        for i, url in enumerate(urls, 1):
            try:
                logger.info(f"[{category}] Procesando {i}/{len(urls)}: {url}")
                
                if self.scrape_url(url, category):
                    successful += 1
                
                # Pausa entre requests para ser respetuosos
                time.sleep(1)  # Reducido para procesar más rápido
                
            except KeyboardInterrupt:
                logger.info("Interrupción por teclado recibida")
                break
            except Exception as e:
                logger.error(f"Error al procesar {url}: {e}")
                continue
        
        logger.info(f"Categoría {category} completada: {successful}/{len(urls)} exitosos")
    
    def generate_summary_report(self):
        """Generar reporte resumen del scraping"""
        report = f"""# Reporte de Scraping - Colombina
        
Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
URLs procesadas exitosamente: {len(self.processed_urls)}
URLs fallidas: {len(self.failed_urls)}

## Estructura de archivos generados:

```
{self.base_dir}/
├── productos/          # Páginas de productos
├── categorias/         # Páginas de categorías
├── institucional/      # Páginas corporativas
├── noticias/          # Blog y noticias
├── contacto/          # Información de contacto
├── social/            # Enlaces a redes sociales
├── externos/          # Enlaces externos
└── otros/             # Otros contenidos
```

## URLs fallidas:
"""
        
        for url, error in self.failed_urls:
            report += f"- {url}: {error}\n"
        
        # Guardar reporte
        with open(f"{self.base_dir}/SCRAPING_REPORT.md", 'w', encoding='utf-8') as f:
            f.write(report)
        
        logger.info(f"Reporte guardado en: {self.base_dir}/SCRAPING_REPORT.md")
    
    def run_scraping(self, max_urls_per_category=None):
        """Ejecutar el proceso completo de scraping"""
        logger.info("Iniciando proceso de scraping a Markdown...")
        
        # Cargar links
        categories = self.load_links()
        
        # Procesar cada categoría
        priority_categories = ['productos', 'categorias', 'institucional', 'noticias']
        other_categories = ['contacto', 'social', 'externos', 'otros']
        
        # Procesar categorías prioritarias primero (sin límite si max_urls_per_category es None)
        for category in priority_categories:
            if category in categories:
                self.process_category(category, categories[category], max_urls_per_category)
        
        # Procesar otras categorías
        for category in other_categories:
            if category in categories:
                self.process_category(category, categories[category], max_urls_per_category)
        
        # Generar reporte final
        self.generate_summary_report()
        
        logger.info("Proceso de scraping completado!")
        print(f"\nResumen:")
        print(f"- URLs procesadas: {len(self.processed_urls)}")
        print(f"- URLs fallidas: {len(self.failed_urls)}")
        print(f"- Archivos generados en: {self.base_dir}/")

def main():
    """Función principal"""
    scraper = ColombinaToMarkdown()
    
    try:
        # Ejecutar scraping de TODAS las URLs (sin límite)
        scraper.run_scraping()  # Sin límite - procesar todas las páginas
        
    except KeyboardInterrupt:
        logger.info("Proceso interrumpido por el usuario")
        scraper.generate_summary_report()
    except Exception as e:
        logger.error(f"Error en la ejecución principal: {e}")
        raise

if __name__ == "__main__":
    main()