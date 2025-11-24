#!/usr/bin/env python3
"""
Epic Games Documentation Extractor
Uses Playwright to extract content from Epic Games documentation pages.
"""

import asyncio
import sys
import json
from pathlib import Path
from playwright.async_api import async_playwright


async def extract_epic_docs(url: str, output_file: str = None):
    """
    Extract content from an Epic Games documentation page.
    
    Args:
        url: The documentation URL to extract
        output_file: Optional output file path (defaults to auto-generated name)
    """
    async with async_playwright() as p:
        print(f"🚀 Launching browser...")
        browser = await p.chromium.launch(headless=True)
        
        # Create a new context with realistic settings
        context = await browser.new_context(
            viewport={'width': 1920, 'height': 1080},
            user_agent='Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36'
        )
        
        page = await context.new_page()
        
        print(f"📄 Loading: {url}")
        try:
            # Navigate to the page with longer timeout and less strict wait
            await page.goto(url, wait_until='domcontentloaded', timeout=60000)
            
            # Wait for content to load and any dynamic content
            await page.wait_for_timeout(5000)
            
            print("🔍 Extracting content...")
            
            # Extract the main content
            content_data = await page.evaluate("""
                () => {
                    // Try to find the main content area
                    const selectors = [
                        'article',
                        'main',
                        '[role="main"]',
                        '.documentation-content',
                        '.content',
                        '#content'
                    ];
                    
                    let mainContent = null;
                    for (const selector of selectors) {
                        mainContent = document.querySelector(selector);
                        if (mainContent) break;
                    }
                    
                    if (!mainContent) {
                        mainContent = document.body;
                    }
                    
                    // Extract title
                    const title = document.querySelector('h1')?.textContent?.trim() || 
                                  document.title;
                    
                    // Extract text content with structure
                    const extractContent = (element) => {
                        let text = '';
                        for (const node of element.childNodes) {
                            if (node.nodeType === Node.TEXT_NODE) {
                                const content = node.textContent.trim();
                                if (content) text += content + ' ';
                            } else if (node.nodeType === Node.ELEMENT_NODE) {
                                const tag = node.tagName.toLowerCase();
                                
                                if (['script', 'style', 'nav', 'footer', 'header'].includes(tag)) {
                                    continue;
                                }
                                
                                if (['h1', 'h2', 'h3', 'h4', 'h5', 'h6'].includes(tag)) {
                                    const level = '#'.repeat(parseInt(tag[1]));
                                    text += '\\n\\n' + level + ' ' + node.textContent.trim() + '\\n\\n';
                                } else if (tag === 'p') {
                                    text += node.textContent.trim() + '\\n\\n';
                                } else if (tag === 'pre' || tag === 'code') {
                                    text += '\\n```\\n' + node.textContent.trim() + '\\n```\\n\\n';
                                } else if (tag === 'ul' || tag === 'ol') {
                                    const items = Array.from(node.querySelectorAll('li'));
                                    items.forEach(li => {
                                        text += '- ' + li.textContent.trim() + '\\n';
                                    });
                                    text += '\\n';
                                } else if (tag === 'blockquote') {
                                    text += '> ' + node.textContent.trim() + '\\n\\n';
                                } else {
                                    text += extractContent(node);
                                }
                            }
                        }
                        return text;
                    };
                    
                    const content = extractContent(mainContent);
                    
                    return {
                        title: title,
                        content: content.trim(),
                        url: window.location.href
                    };
                }
            """)
            
            # Generate output filename if not provided
            if not output_file:
                # Create filename from URL
                url_parts = url.rstrip('/').split('/')
                page_name = url_parts[-1] if url_parts[-1] else 'documentation'
                output_file = f"{page_name}.md"
            
            # Ensure .md extension
            if not output_file.endswith('.md'):
                output_file += '.md'
            
            # Create the markdown content
            markdown_content = f"""# {content_data['title']}

**Source:** {content_data['url']}

**Extracted:** {asyncio.get_event_loop().time()}

---

{content_data['content']}
"""
            
            # Write to file
            output_path = Path(output_file)
            output_path.write_text(markdown_content, encoding='utf-8')
            
            print(f"✅ Content extracted successfully!")
            print(f"📝 Saved to: {output_path.absolute()}")
            print(f"📊 Size: {len(markdown_content)} characters")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            return False
        finally:
            await browser.close()
    
    return True


async def main():
    if len(sys.argv) < 2:
        print("Usage: python3 extract_epic_docs.py <url> [output_file]")
        print("\nExample:")
        print("  python3 extract_epic_docs.py https://dev.epicgames.com/documentation/en-us/unreal-engine/reflection-system-in-unreal-engine")
        print("  python3 extract_epic_docs.py <url> unreal_reflection.md")
        sys.exit(1)
    
    url = sys.argv[1]
    output_file = sys.argv[2] if len(sys.argv) > 2 else None
    
    await extract_epic_docs(url, output_file)


if __name__ == "__main__":
    asyncio.run(main())
