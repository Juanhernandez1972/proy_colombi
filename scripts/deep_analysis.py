#!/usr/bin/env python3
"""
ANALISIS EXHAUSTIVO DE PRODUCTOS COLOMBINA
==========================================
Buscar los 652 productos reales mediante análisis profundo
"""

import requests
from bs4 import BeautifulSoup
import json
import re
from urllib.parse import urljoin
import time

class DeepProductAnalyzer:
    def __init__(self):
        self.base_url = "https://colombina.com"
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.8,en-US;q=0.5,en;q=0.3',
            'Accept-Encoding': 'gzip, deflate, br',
            'Connection': 'keep-alive',
        })
        
    def analyze_main_page(self):
        """Análisis exhaustivo de la página principal"""
        url = f"{self.base_url}/co-es/product"
        
        print("ANALISIS EXHAUSTIVO DE PRODUCTOS COLOMBINA")
        print("=" * 60)
        print(f"URL: {url}")
        
        try:
            response = self.session.get(url, timeout=15)
            soup = BeautifulSoup(response.content, 'html.parser')
            
            print(f"Status: {response.status_code}")
            print(f"Tamaño: {len(response.content):,} bytes")
            
            # 1. Buscar mención específica de 652
            self.search_652_reference(response.text)
            
            # 2. Analizar scripts JavaScript más prometedores
            self.analyze_javascript_scripts(soup)
            
            # 3. Buscar endpoints de API
            endpoints = self.find_api_endpoints(soup, response.text)
            
            # 4. Probar endpoints encontrados
            if endpoints:
                self.test_found_endpoints(endpoints)
            
            # 5. Buscar botones de carga dinámica
            self.analyze_load_more_buttons(soup)
            
            # 6. Analizar estructura DOM grande
            self.analyze_large_containers(soup)
            
        except Exception as e:
            print(f"Error: {e}")
            import traceback
            traceback.print_exc()
    
    def search_652_reference(self, html_text):
        """Buscar referencias específicas a 652 productos"""
        print("\nBUSQUEDA DE REFERENCIA A 652 PRODUCTOS:")
        
        target_numbers = ['652', '651', '650', '600', '700']
        
        for num in target_numbers:
            if num in html_text:
                print(f"Encontrado: {num}")
                
                contexts = re.findall(rf'.{{0,100}}{num}.{{0,100}}', html_text)
                
                for i, context in enumerate(contexts[:2], 1):
                    clean_context = re.sub(r'\s+', ' ', context.strip())
                    print(f"  Contexto {i}: {clean_context}")
            else:
                print(f"No encontrado: {num}")
    
    def analyze_javascript_scripts(self, soup):
        """Analizar scripts JavaScript grandes con datos de productos"""
        print("\nANALISIS DE SCRIPTS JAVASCRIPT:")
        
        scripts = soup.find_all('script')
        large_scripts = []
        
        for i, script in enumerate(scripts):
            content = script.get_text()
            if len(content) > 5000:  # Scripts grandes
                product_count = len(re.findall(r'product', content, re.IGNORECASE))
                if product_count > 10:
                    large_scripts.append((i, len(content), product_count, content))
        
        print(f"Scripts grandes con productos: {len(large_scripts)}")
        
        for i, size, prod_count, content in large_scripts[:3]:
            print(f"  Script #{i}: {size:,} chars, {prod_count} menciones 'product'")
            
            # Buscar arrays JSON grandes
            self.find_product_arrays_in_script(content)
    
    def find_product_arrays_in_script(self, script_content):
        """Buscar arrays de productos en scripts JavaScript"""
        print("    Buscando arrays de productos...")
        
        # Buscar arrays que contengan 'product'
        array_patterns = [
            r'\[[\s\S]*?product[\s\S]*?\]',
            r'products\s*:\s*\[[\s\S]*?\]',
            r'items\s*:\s*\[[\s\S]*?\]',
            r'data\s*:\s*\[[\s\S]*?\]'
        ]
        
        for pattern in array_patterns:
            matches = re.findall(pattern, script_content, re.IGNORECASE)
            
            for match in matches:
                if len(match) > 1000:  # Arrays grandes
                    # Contar elementos aproximados
                    element_count = match.count('{')
                    print(f"    Array encontrado: ~{element_count} elementos, {len(match)} chars")
                    
                    if element_count > 100:
                        print(f"    *** POSIBLE ARRAY COMPLETO DE PRODUCTOS ***")
                        
                        # Intentar extraer una muestra
                        try:
                            # Limpiar y intentar parsear una pequeña muestra
                            sample = match[:500] + '...]'
                            print(f"    Muestra: {sample}")
                        except:
                            pass
    
    def find_api_endpoints(self, soup, html_text):
        """Buscar endpoints de API para productos"""
        print("\nBUSQUEDA DE ENDPOINTS DE API:")
        
        # Buscar URLs que contengan api, product, catalog
        url_patterns = [
            r'https?://[^\s"\']+/api[^\s"\']*',
            r'https?://[^\s"\']+/product[^\s"\']*',
            r'https?://[^\s"\']+/catalog[^\s"\']*',
            r'/api/[^\s"\']+',
            r'/ajax/[^\s"\']+product[^\s"\']*',
            r'"url":\s*"([^"]+api[^"]*)"',
            r'"endpoint":\s*"([^"]+)"'
        ]
        
        all_urls = set()
        
        for pattern in url_patterns:
            matches = re.findall(pattern, html_text)
            for match in matches:
                if isinstance(match, tuple):
                    match = match[0]
                
                if match and any(keyword in match.lower() for keyword in ['product', 'api', 'catalog']):
                    if match.startswith('/'):
                        match = urljoin(self.base_url, match)
                    all_urls.add(match)
        
        endpoints = list(all_urls)
        print(f"Endpoints encontrados: {len(endpoints)}")
        
        for endpoint in endpoints[:8]:
            print(f"  - {endpoint}")
        
        return endpoints
    
    def test_found_endpoints(self, endpoints):
        """Probar endpoints encontrados"""
        print("\nPROBANDO ENDPOINTS ENCONTRADOS:")
        
        working_apis = []
        
        for endpoint in endpoints[:10]:  # Probar primeros 10
            try:
                print(f"Probando: {endpoint}")
                
                response = self.session.get(endpoint, timeout=8)
                print(f"  Status: {response.status_code}")
                
                if response.status_code == 200:
                    content_type = response.headers.get('content-type', '')
                    
                    if 'json' in content_type.lower():
                        try:
                            data = response.json()
                            
                            if isinstance(data, list):
                                print(f"  JSON Array con {len(data)} elementos")
                                if len(data) > 100:
                                    print(f"  *** POSIBLE API COMPLETA: {len(data)} productos ***")
                                    working_apis.append((endpoint, len(data)))
                            
                            elif isinstance(data, dict):
                                print(f"  JSON Object con claves: {list(data.keys())[:5]}")
                                
                                # Buscar listas dentro del objeto
                                for key, value in data.items():
                                    if isinstance(value, list) and len(value) > 50:
                                        print(f"    Lista '{key}': {len(value)} elementos")
                                        if len(value) > 100:
                                            working_apis.append((endpoint, len(value)))
                        
                        except:
                            print(f"  No es JSON valido")
                    else:
                        print(f"  Content-Type: {content_type}")
                
                time.sleep(0.5)
                
            except Exception as e:
                print(f"  Error: {e}")
        
        if working_apis:
            print(f"\nAPIS EXITOSOS:")
            for url, count in working_apis:
                print(f"  {url} -> {count} productos")
                return working_apis
        else:
            print("No se encontraron APIs funcionales")
            return []
    
    def analyze_load_more_buttons(self, soup):
        """Buscar botones de carga dinámica"""
        print("\nBUSQUEDA DE BOTONES DE CARGA DINAMICA:")
        
        # Buscar botones con texto relacionado
        all_buttons = soup.find_all(['button', 'a', 'div', 'span'])
        load_buttons = []
        
        for btn in all_buttons:
            btn_text = btn.get_text().strip().lower()
            btn_classes = ' '.join(btn.get('class', [])).lower()
            
            load_keywords = ['load', 'more', 'mas', 'cargar', 'siguiente', 'ver mas', 'show more']
            
            if any(keyword in btn_text for keyword in load_keywords):
                load_buttons.append(btn)
            elif any(keyword in btn_classes for keyword in load_keywords):
                load_buttons.append(btn)
        
        print(f"Elementos de carga encontrados: {len(load_buttons)}")
        
        for btn in load_buttons[:5]:
            print(f"  Elemento: <{btn.name}>")
            print(f"  Texto: '{btn.get_text().strip()}'")
            print(f"  Clases: {btn.get('class', [])}")
            
            # Buscar atributos data-*
            data_attrs = {k: v for k, v in btn.attrs.items() if k.startswith('data-')}
            if data_attrs:
                print(f"  Atributos data: {data_attrs}")
            print()
    
    def analyze_large_containers(self, soup):
        """Analizar contenedores DOM grandes"""
        print("\nANALISIS DE CONTENEDORES GRANDES:")
        
        containers = soup.find_all(['div', 'section', 'ul', 'ol'])
        large_containers = []
        
        for container in containers:
            child_count = len(list(container.children))
            if child_count > 20:
                large_containers.append((container, child_count))
        
        large_containers.sort(key=lambda x: x[1], reverse=True)
        
        print(f"Contenedores con muchos hijos: {len(large_containers)}")
        
        for container, child_count in large_containers[:3]:
            classes = ' '.join(container.get('class', []))
            print(f"  <{container.name} class='{classes}'>: {child_count} hijos")
            
            # Contar elementos que parecen productos
            children_with_images = len([child for child in container.children if hasattr(child, 'find') and child.find('img')])
            children_with_links = len([child for child in container.children if hasattr(child, 'find') and child.find('a')])
            
            print(f"    Hijos con imágenes: {children_with_images}")
            print(f"    Hijos con enlaces: {children_with_links}")
            
            if children_with_images > 50 and children_with_links > 50:
                print(f"    *** POSIBLE CONTENEDOR DE PRODUCTOS ***")

def main():
    analyzer = DeepProductAnalyzer()
    analyzer.analyze_main_page()

if __name__ == "__main__":
    main()