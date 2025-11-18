const { app, BrowserWindow, globalShortcut, Tray, nativeImage } = require('electron');
const path = require('path');
const fetch = require('node-fetch');

let mainWindow;
let tray;

function createWindow() {
  mainWindow = new BrowserWindow({
    width: 440,
    height: 600,
    minWidth: 300,
    minHeight: 300,
    frame: false,
    transparent: true,
    alwaysOnTop: true,
    skipTaskbar: true,
    resizable: true,
    maximizable: false,
    minimizable: false,
    hasShadow: true,
    vibrancy: 'light',
    visualEffectState: 'active',
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
      sandbox: false  // Disable sandbox to allow path module in preload
    }
  });
  
  // Explicitly enable resizing from all sides
  mainWindow.setResizable(true);

  mainWindow.setContentProtection(true); 
  
  // On Windows, ensure the window can be resized from all edges
  if (process.platform === 'win32') {
    // Windows-specific: ensure transparency doesn't prevent resizing
    mainWindow.setResizable(true);
    mainWindow.once('ready-to-show', () => {
      mainWindow.setResizable(true);
      mainWindow.show();
    });
  } else {
    mainWindow.once('ready-to-show', () => {
      mainWindow.show();
    });
  }
  
  mainWindow.loadFile('index.html');
  
  // Open DevTools automatically (for debugging)
  // You can comment this out in production
  mainWindow.webContents.openDevTools();
  
  // Log when renderer is ready
  mainWindow.webContents.once('did-finish-load', () => {
    console.log('[MAIN] Renderer finished loading');
    console.log('[MAIN] Checking if preload script loaded...');
    
    // Try to execute JavaScript in renderer to verify it's ready
    mainWindow.webContents.executeJavaScript(`
      console.log('[MAIN->RENDERER] Direct JavaScript execution test');
      if (typeof window.electronAPI !== 'undefined') {
        console.log('[MAIN->RENDERER] window.electronAPI exists!');
        return 'electronAPI exists';
      } else {
        console.error('[MAIN->RENDERER] window.electronAPI does NOT exist!');
        return 'electronAPI missing';
      }
    `).then(result => {
      console.log('[MAIN] Renderer response:', result);
    }).catch(err => {
      console.error('[MAIN] Error executing JavaScript in renderer:', err);
    });
    
    console.log('[MAIN] Sending test IPC message to verify communication...');
    // Send a test message after a short delay to ensure renderer is ready
    setTimeout(() => {
      console.log('[MAIN] Sending test IPC message...');
      mainWindow.webContents.send('action-result', { 
        action: 'test', 
        result: { message: 'Test IPC message from main process' } 
      });
      console.log('[MAIN] Test IPC message sent');
    }, 2000);
  });
  
  // Also listen for console messages from renderer
  mainWindow.webContents.on('console-message', (event, level, message) => {
    if (message.includes('[RENDERER]') || message.includes('[PRELOAD]')) {
      console.log(`[RENDERER-CONSOLE] ${message}`);
    }
  });
}

app.whenReady().then(() => {
  createWindow();
  
  // Create tray icon with error handling
  try {
    const iconPath = path.join(__dirname, 'tray-icon.png');
    const icon = nativeImage.createFromPath(iconPath);
    if (icon.isEmpty()) {
      console.warn('Tray icon is empty, skipping tray creation');
    } else {
      tray = new Tray(icon);
  tray.setToolTip('Invisible Assistant Prototype');
    }
  } catch (error) {
    console.warn('Failed to create tray icon:', error.message);
  }

  const isMac = process.platform === 'darwin';
  const mod = isMac ? 'Command' : 'Control';

  const shortcuts = {
    'screen': `${mod}+1`,      // Ctrl+1: Switch to Screen tab
    'screenshot': 'Alt+X',     // Alt+X: Take screenshot
    'idea': `${mod}+2`,        // Ctrl+2: Switch to Idea tab
    'code': `${mod}+3`,        // Ctrl+3: Switch to Code tab
    'walkthrough': `${mod}+4`, // Ctrl+4: Switch to Walk Through tab
    'tests': `${mod}+5`,       // Ctrl+5: Switch to Test Cases tab
    'moveLeft': `${mod}+Left`,
    'moveRight': `${mod}+Right`,
    'moveUp': `${mod}+Up`,
    'moveDown': `${mod}+Down`
  };

  for (const [action, combo] of Object.entries(shortcuts)) {
    const ok = globalShortcut.register(combo, async () => {
      console.log('\n========== SHORTCUT TRIGGERED ==========');
      console.log(`[DEBUG] Time: ${new Date().toISOString()}`);
      console.log(`[DEBUG] Shortcut: ${combo}`);
      console.log(`[DEBUG] Action: ${action}`);
      console.log('=========================================\n');
      
      try {
        // Handle tab switching actions (screen, idea, code, walkthrough, tests)
        if (['screen', 'idea', 'code', 'walkthrough', 'tests'].includes(action)) {
          console.log(`[DEBUG] Tab switch action: ${action}`);
          mainWindow.webContents.executeJavaScript(`
            if (typeof switchTab === 'function') {
              switchTab('${action}');
              'Tab switched to ${action}';
            } else {
              'switchTab function not available';
            }
          `).then(result => {
            console.log(`[DEBUG] Tab switch result: ${result}`);
          }).catch(err => {
            console.error(`[DEBUG] Tab switch error:`, err);
          });
          return;
        }
        
        // For screenshot action, use /capture to get OCR text, then call OpenAI endpoints
        if (action === 'screenshot') {
          console.log(`[DEBUG] Screenshot action: Step 1 - Calling /capture endpoint...`);
          let captureResp;
          try {
            captureResp = await fetch('http://127.0.0.1:8000/capture', {
              method: 'POST',
              headers: { 'Authorization': 'Bearer local-secret' }
            });
            
            if (!captureResp.ok) {
              throw new Error(`Capture failed: ${captureResp.status}`);
            }
            
            const captureData = await captureResp.json();
            console.log(`[DEBUG] Capture response received`);
            console.log(`[DEBUG]   Has image_path: ${!!captureData.image_path}`);
            console.log(`[DEBUG]   Has OCR text: ${!!captureData.text}`);
            
            // Send screenshot to renderer first
            if (captureData.image_path) {
              console.log(`[DEBUG] Sending screenshot to renderer: ${captureData.image_path}`);
              mainWindow.webContents.send('action-result', {
                action: 'screenshot',
                result: { image_path: captureData.image_path }
              });
              // Direct DOM manipulation (same pattern as other tabs)
              const screenshotDataStr = JSON.stringify({ action: 'screenshot', result: { image_path: captureData.image_path } });
              mainWindow.webContents.executeJavaScript(`
                (function() {
                  console.log('[MAIN->RENDERER] Direct screenshot update');
                  try {
                    const data = ${screenshotDataStr};
                    const container = document.getElementById('screenshot-container');
                    const image = document.getElementById('screenshot-image');
                    const placeholder = document.getElementById('screenshot-placeholder');
                    const tabPanel = document.getElementById('tab-screen');
                    
                    if (!container || !image) {
                      console.error('[MAIN->RENDERER] Container or image element not found');
                      return 'Elements not found';
                    }
                    
                    if (data.result && data.result.image_path) {
                      const imageUrl = window.electronAPI ? window.electronAPI.pathToFileUrl(data.result.image_path) : 'file:///' + data.result.image_path.replace(/\\\\/g, '/');
                      console.log('[MAIN->RENDERER] Setting image URL:', imageUrl);
                      
                      container.style.display = 'block';
                      image.style.display = 'block';
                      if (placeholder) placeholder.style.display = 'none';
                      image.src = imageUrl;
                      
                      // Don't auto-switch - just update content, user can switch manually
                      console.log('[MAIN->RENDERER] Screenshot displayed (tab not switched)');
                      
                      image.onload = () => {
                        console.log('[MAIN->RENDERER] Image loaded successfully!');
                      };
                      
                      image.onerror = (e) => {
                        console.error('[MAIN->RENDERER] Image load error:', e);
                      };
                      
                      return 'Screenshot displayed';
                    } else {
                      console.error('[MAIN->RENDERER] No image_path in data');
                      return 'No image_path';
                    }
                  } catch (e) {
                    console.error('[MAIN->RENDERER] Error:', e);
                    return 'Error: ' + e.message;
                  }
                })();
              `).catch(err => console.error(`[DEBUG] Direct screenshot update error:`, err));
            }
            
            // If we have image_path, call OpenAI endpoints with image (send directly to GPT-4o vision)
            if (captureData.image_path) {
              console.log(`[DEBUG] Image captured (${captureData.image_path}), calling OpenAI endpoints with image...`);
              
              // Call all three endpoints in parallel with image_path
              const [ideaResp, codeResp, walkthroughResp] = await Promise.all([
                fetch('http://127.0.0.1:8000/idea', {
                  method: 'POST',
                  headers: {
                    'Authorization': 'Bearer local-secret',
                    'Content-Type': 'application/json'
                  },
                  body: JSON.stringify({ image_path: captureData.image_path })
                }),
                fetch('http://127.0.0.1:8000/code', {
                  method: 'POST',
                  headers: {
                    'Authorization': 'Bearer local-secret',
                    'Content-Type': 'application/json'
                  },
                  body: JSON.stringify({ image_path: captureData.image_path })
                }),
                fetch('http://127.0.0.1:8000/walkthrough', {
                  method: 'POST',
                  headers: {
                    'Authorization': 'Bearer local-secret',
                    'Content-Type': 'application/json'
                  },
                  body: JSON.stringify({ image_path: captureData.image_path })
                })
              ]);
              
              // Process responses
              if (ideaResp.ok) {
                const ideaData = await ideaResp.json();
                console.log(`[DEBUG] Idea response received`);
                console.log(`[DEBUG]   Idea data keys:`, Object.keys(ideaData));
                console.log(`[DEBUG]   Idea has text:`, !!ideaData.text);
                console.log(`[DEBUG]   Idea has error:`, !!ideaData.error);
                if (ideaData.error) {
                  console.error(`[DEBUG]   Error message:`, ideaData.error);
                }
                const ideaContent = ideaData.text || ideaData.response || (ideaData.error ? `Error: ${ideaData.error}` : JSON.stringify(ideaData));
                console.log(`[DEBUG]   Idea content length: ${ideaContent.length} chars`);
                
                mainWindow.webContents.send('action-result', {
                  action: 'idea',
                  result: ideaData
                });
                console.log(`[DEBUG] Idea result sent to renderer`);
                
                // Direct DOM update using ChatGPTRenderer
                const ideaDataStr = JSON.stringify({ action: 'idea', result: ideaData });
                mainWindow.webContents.executeJavaScript(`
                  (function() {
                    console.log('[MAIN->RENDERER] Direct idea update with ChatGPTRenderer');
                    try {
                      const data = ${ideaDataStr};
                      const el = document.getElementById('idea-content');
                      
                      if (!el) {
                        console.error('[MAIN->RENDERER] idea-content element not found');
                        return 'Element not found';
                      }
                      
                      const content = data.result.text || data.result.response || (data.result.error ? 'Error: ' + data.result.error : JSON.stringify(data.result));
                      console.log('[MAIN->RENDERER] Idea content length:', content.length);
                      
                      // Check for errors
                      const hasError = data.result.error || 
                                      (content && (content.toLowerCase().includes("unable to assist") || 
                                                  content.toLowerCase().includes("content policy") ||
                                                  content.toLowerCase().includes("cannot process")));
                      
                      if (hasError) {
                        const errorMsg = data.result.error || content;
                        el.innerHTML = '<div class="text-content" style="border-left-color: #f48771;"><h3 style="color: #f48771;">⚠️ Error</h3><p style="color: #2c2c2c;">' + 
                                      errorMsg.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</p></div>';
                      } else {
                        // Use ChatGPTRenderer for highlighting
                        if (typeof ChatGPTRenderer === 'undefined') {
                          console.error('[MAIN->RENDERER] ChatGPTRenderer not available, using plain text');
                          el.innerHTML = '<pre style="white-space: pre-wrap; font-family: inherit; background: rgba(0,0,0,0.02); padding: 15px; border-radius: 5px; color: #2c2c2c; line-height: 1.8;">' + 
                                        content.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</pre>';
                        } else {
                          if (!window.ideaRenderer) {
                            window.ideaRenderer = new ChatGPTRenderer('idea-content', 'highlight');
                          }
                          window.ideaRenderer.render(content);
                          console.log('[MAIN->RENDERER] Idea content rendered with ChatGPTRenderer');
                        }
                      }
                      
                      // Force content to be visible
                      el.style.display = 'block';
                      el.style.visibility = 'visible';
                      el.style.opacity = '1';
                      el.style.height = 'auto';
                      el.style.minHeight = '50px';
                      
                      console.log('[MAIN->RENDERER] Idea content updated (tab not switched)');
                      return 'Idea updated - content length: ' + content.length;
                    } catch (e) {
                      console.error('[MAIN->RENDERER] Error:', e);
                      return 'Error: ' + e.message;
                    }
                  })();
                `).catch(err => console.error(`[DEBUG] Direct idea update error:`, err));
              } else {
                console.error(`[DEBUG] Idea response failed: ${ideaResp.status}`);
                const errorText = await ideaResp.text();
                console.error(`[DEBUG]   Error:`, errorText);
                mainWindow.webContents.send('action-error', {
                  action: 'idea',
                  error: `HTTP ${ideaResp.status}: ${errorText}`
                });
              }
              
              if (codeResp.ok) {
                const codeData = await codeResp.json();
                console.log(`[DEBUG] Code response received`);
                console.log(`[DEBUG]   Code data keys:`, Object.keys(codeData));
                console.log(`[DEBUG]   Code has text:`, !!codeData.text);
                console.log(`[DEBUG]   Code has error:`, !!codeData.error);
                if (codeData.error) {
                  console.error(`[DEBUG]   Error message:`, codeData.error);
                }
                const codeContent = codeData.text || codeData.response || (codeData.error ? `Error: ${codeData.error}` : JSON.stringify(codeData));
                console.log(`[DEBUG]   Code content length: ${codeContent.length} chars`);
                
                mainWindow.webContents.send('action-result', {
                  action: 'code',
                  result: codeData
                });
                console.log(`[DEBUG] Code result sent to renderer`);
                
                // Direct DOM update using ChatGPTRenderer
                const codeDataStr = JSON.stringify({ action: 'code', result: codeData });
                mainWindow.webContents.executeJavaScript(`
                  (function() {
                    console.log('[MAIN->RENDERER] Direct code update with ChatGPTRenderer');
                    try {
                      const data = ${codeDataStr};
                      const el = document.getElementById('code-content');
                      
                      if (!el) {
                        console.error('[MAIN->RENDERER] code-content element not found');
                        return 'Element not found';
                      }
                      
                      const content = data.result.text || data.result.response || (data.result.error ? 'Error: ' + data.result.error : JSON.stringify(data.result));
                      console.log('[MAIN->RENDERER] Code content length:', content.length);
                      
                      // Check for errors
                      const hasError = data.result.error || 
                                      (content && (content.toLowerCase().includes("unable to assist") || 
                                                  content.toLowerCase().includes("content policy") ||
                                                  content.toLowerCase().includes("cannot process")));
                      
                      if (hasError) {
                        const errorMsg = data.result.error || content;
                        el.innerHTML = '<div class="text-content" style="border-left-color: #f48771;"><h3 style="color: #f48771;">⚠️ Error</h3><p style="color: #d4d4d4;">' + 
                                      errorMsg.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</p></div>';
                      } else {
                        // Use ChatGPTRenderer for highlighting
                        if (typeof ChatGPTRenderer === 'undefined') {
                          console.error('[MAIN->RENDERER] ChatGPTRenderer not available, using plain text');
                          el.innerHTML = '<pre style="white-space: pre-wrap; font-family: \\'Courier New\\', monospace; background: rgba(0,0,0,0.02); padding: 15px; border-radius: 5px; color: #333; line-height: 1.6;">' + 
                                        content.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</pre>';
                        } else {
                          if (!window.codeRenderer) {
                            window.codeRenderer = new ChatGPTRenderer('code-content', 'highlight');
                          }
                          window.codeRenderer.render(content);
                          console.log('[MAIN->RENDERER] Code content rendered with ChatGPTRenderer');
                        }
                      }
                      
                      // Force content to be visible
                      el.style.display = 'block';
                      el.style.visibility = 'visible';
                      el.style.opacity = '1';
                      el.style.height = 'auto';
                      el.style.minHeight = '50px';
                      
                      console.log('[MAIN->RENDERER] Code content updated (tab not switched)');
                      return 'Code updated - content length: ' + content.length;
                    } catch (e) {
                      console.error('[MAIN->RENDERER] Error:', e);
                      return 'Error: ' + e.message;
                    }
                  })();
                `).catch(err => console.error(`[DEBUG] Direct code update error:`, err));
              } else {
                console.error(`[DEBUG] Code response failed: ${codeResp.status}`);
                const errorText = await codeResp.text();
                console.error(`[DEBUG]   Error:`, errorText);
                mainWindow.webContents.send('action-error', {
                  action: 'code',
                  error: `HTTP ${codeResp.status}: ${errorText}`
                });
              }
              
              if (walkthroughResp.ok) {
                const walkthroughData = await walkthroughResp.json();
                console.log(`[DEBUG] Walkthrough response received`);
                console.log(`[DEBUG]   Walkthrough data keys:`, Object.keys(walkthroughData));
                console.log(`[DEBUG]   Walkthrough has text:`, !!walkthroughData.text);
                console.log(`[DEBUG]   Walkthrough has error:`, !!walkthroughData.error);
                if (walkthroughData.error) {
                  console.error(`[DEBUG]   Error message:`, walkthroughData.error);
                }
                const walkthroughContent = walkthroughData.text || walkthroughData.response || (walkthroughData.error ? `Error: ${walkthroughData.error}` : JSON.stringify(walkthroughData));
                console.log(`[DEBUG]   Walkthrough content length: ${walkthroughContent.length} chars`);
                
                mainWindow.webContents.send('action-result', {
                  action: 'walkthrough',
                  result: walkthroughData
                });
                console.log(`[DEBUG] Walkthrough result sent to renderer`);
                
                // Direct DOM update using ChatGPTRenderer
                const walkthroughDataStr = JSON.stringify({ action: 'walkthrough', result: walkthroughData });
                mainWindow.webContents.executeJavaScript(`
                  (function() {
                    console.log('[MAIN->RENDERER] Direct walkthrough update with ChatGPTRenderer');
                    try {
                      const data = ${walkthroughDataStr};
                      const el = document.getElementById('walkthrough-content');
                      
                      if (!el) {
                        console.error('[MAIN->RENDERER] walkthrough-content element not found');
                        return 'Element not found';
                      }
                      
                      const content = data.result.text || data.result.response || (data.result.error ? 'Error: ' + data.result.error : JSON.stringify(data.result));
                      console.log('[MAIN->RENDERER] Walkthrough content length:', content.length);
                      
                      // Check for errors
                      const hasError = data.result.error || 
                                      (content && (content.toLowerCase().includes("unable to assist") || 
                                                  content.toLowerCase().includes("content policy") ||
                                                  content.toLowerCase().includes("cannot process")));
                      
                      if (hasError) {
                        const errorMsg = data.result.error || content;
                        el.innerHTML = '<div class="text-content" style="border-left-color: #f48771;"><h3 style="color: #f48771;">⚠️ Error</h3><p style="color: #2c2c2c;">' + 
                                      errorMsg.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</p></div>';
                      } else {
                        // Use ChatGPTRenderer for highlighting
                        if (typeof ChatGPTRenderer === 'undefined') {
                          console.error('[MAIN->RENDERER] ChatGPTRenderer not available, using plain text');
                          el.innerHTML = '<pre style="white-space: pre-wrap; font-family: inherit; background: rgba(0,0,0,0.02); padding: 15px; border-radius: 5px; color: #333; line-height: 1.6;">' + 
                                        content.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</pre>';
                        } else {
                          if (!window.walkthroughRenderer) {
                            window.walkthroughRenderer = new ChatGPTRenderer('walkthrough-content', 'highlight');
                          }
                          window.walkthroughRenderer.render(content);
                          console.log('[MAIN->RENDERER] Walkthrough content rendered with ChatGPTRenderer');
                        }
                      }
                      
                      // Force content to be visible
                      el.style.display = 'block';
                      el.style.visibility = 'visible';
                      el.style.opacity = '1';
                      el.style.height = 'auto';
                      el.style.minHeight = '50px';
                      
                      console.log('[MAIN->RENDERER] Walkthrough content updated (tab not switched)');
                      return 'Walkthrough updated - content length: ' + content.length;
                    } catch (e) {
                      console.error('[MAIN->RENDERER] Error:', e);
                      return 'Error: ' + e.message;
                    }
                  })();
                `).catch(err => console.error(`[DEBUG] Direct walkthrough update error:`, err));
              } else {
                console.error(`[DEBUG] Walkthrough response failed: ${walkthroughResp.status}`);
                const errorText = await walkthroughResp.text();
                console.error(`[DEBUG]   Error:`, errorText);
                mainWindow.webContents.send('action-error', {
                  action: 'walkthrough',
                  error: `HTTP ${walkthroughResp.status}: ${errorText}`
                });
              }
            }
            
            return;
          } catch (captureError) {
            console.error(`[DEBUG] Capture/OpenAI error:`, captureError);
            mainWindow.webContents.send('action-error', {
              action: 'screenshot',
              error: `Failed to process screenshot: ${captureError.message}`
            });
            return;
          }
        }
        
        // For other actions, use original endpoint
        const endpoint = action;
        console.log(`[DEBUG] Step 1: Endpoint mapping`);
        console.log(`[DEBUG]   Action: ${action} -> Endpoint: ${endpoint}`);
        console.log(`[DEBUG] Step 2: Preparing request`);
        console.log(`[DEBUG]   URL: http://127.0.0.1:8000/${endpoint}`);
        console.log(`[DEBUG]   Method: POST`);
        console.log(`[DEBUG]   Authorization: Bearer local-secret`);
        
        let resp;
        try {
          console.log(`[DEBUG] Step 3: Initiating fetch request (no timeout)...`);
          console.log(`[DEBUG]   Waiting for backend response...`);
          const startTime = Date.now();
          
          // No timeout - let it take as long as needed
          resp = await fetch(`http://127.0.0.1:8000/${endpoint}`, { 
            method: 'POST', 
            headers: { 'Authorization': 'Bearer local-secret' }
          });
          
          const fetchTime = Date.now() - startTime;
          console.log(`[DEBUG] Step 4: Fetch promise resolved`);
          console.log(`[DEBUG]   Time elapsed: ${fetchTime}ms (${(fetchTime/1000).toFixed(2)}s)`);
          console.log(`[DEBUG]   Status: ${resp.status} ${resp.statusText}`);
          console.log(`[DEBUG]   Headers:`, Object.fromEntries(resp.headers.entries()));
          
          const duration = Date.now() - startTime;
          console.log(`[DEBUG] Step 5: Request completed`);
          console.log(`[DEBUG]   Total time: ${duration}ms (${(duration/1000).toFixed(2)}s)`);
        } catch (fetchError) {
          console.error('\n[DEBUG] Step 4: FETCH ERROR');
          console.error(`[DEBUG]   Error type: ${fetchError.constructor.name}`);
          console.error(`[DEBUG]   Error message: ${fetchError.message}`);
          if (fetchError.stack) {
            console.error(`[DEBUG]   Stack trace:`, fetchError.stack);
          }
          
          const errorMsg = `Connection failed: ${fetchError.message}. Make sure backend server is running on port 8000.`;
          
          console.log(`[DEBUG] Sending error to renderer:`, errorMsg);
          mainWindow.webContents.send('action-error', { 
            action, 
            error: errorMsg
          });
          console.log('[DEBUG] Error sent to renderer\n');
          return;
        }
        
        if (!resp.ok) {
          console.error(`[DEBUG] Step 5: HTTP ERROR`);
          console.error(`[DEBUG]   Status: ${resp.status} ${resp.statusText}`);
          const errorText = await resp.text();
          console.error(`[DEBUG]   Response body:`, errorText);
          console.log(`[DEBUG] Sending HTTP error to renderer...`);
          mainWindow.webContents.send('action-error', { 
            action, 
            error: `HTTP ${resp.status}: ${errorText}` 
          });
          return;
        }
        
        console.log(`[DEBUG] Step 6: Parsing JSON response...`);
        const responseText = await resp.text();
        console.log(`[DEBUG] Step 6.5: Response text received (length: ${responseText.length} chars)`);
        console.log(`[DEBUG] Step 6.6: Response text preview: ${responseText.substring(0, 200)}...`);
        
        let json;
        try {
          json = JSON.parse(responseText);
        } catch (parseError) {
          console.error(`[DEBUG] Step 6.7: JSON parse error:`, parseError);
          console.error(`[DEBUG] Full response text:`, responseText);
          throw parseError;
        }
        
        console.log(`[DEBUG] Step 7: JSON parsed successfully`);
        console.log(`[DEBUG]   Response keys:`, Object.keys(json));
        console.log(`[DEBUG]   Has image_path:`, !!json.image_path);
        
        // Print image path immediately after receiving response
        if (json.image_path) {
          console.log(`\n[DEBUG] ========== IMAGE PATH RECEIVED ==========`);
          console.log(`[DEBUG] Image path: ${json.image_path}`);
          // Check if file exists (on Node.js side)
          const fs = require('fs');
          const path = require('path');
          const absolutePath = path.resolve(json.image_path);
          console.log(`[DEBUG] Image path (absolute): ${absolutePath}`);
          const imageExists = fs.existsSync(json.image_path);
          console.log(`[DEBUG] Image file exists: ${imageExists}`);
          if (imageExists) {
            const stats = fs.statSync(json.image_path);
            console.log(`[DEBUG] Image file size: ${(stats.size / 1024).toFixed(2)} KB`);
            console.log(`[DEBUG] Image file modified: ${new Date(stats.mtime).toISOString()}`);
          } else {
            console.warn(`[DEBUG] WARNING: Image file does not exist at path: ${json.image_path}`);
          }
          console.log(`[DEBUG] =========================================\n`);
        } else {
          console.warn(`[DEBUG] WARNING: No image_path in response!`);
          console.warn(`[DEBUG] Response keys:`, Object.keys(json));
          console.warn(`[DEBUG] Full response:`, JSON.stringify(json, null, 2));
        }
        if (json.text) {
          console.log(`[DEBUG]   Has OCR text: yes (${json.text.length} chars)`);
        }
        console.log(`[DEBUG]   Full response:`, JSON.stringify(json, null, 2));
        
        // Also get OCR text if using capture endpoint
        if (endpoint === 'capture' && json.text) {
          console.log(`[DEBUG] Step 8: OCR text found`);
          console.log(`[DEBUG]   Text length: ${json.text.length} chars`);
          console.log(`[DEBUG]   Text preview: ${json.text.substring(0, 200)}...`);
        } else if (endpoint === 'capture' && !json.text) {
          console.warn(`[DEBUG] Step 8: WARNING - OCR text not found in response`);
          console.warn(`[DEBUG]   Available keys:`, Object.keys(json));
        }
        
        // Send result to renderer
        console.log(`\n[DEBUG] Step 9: Preparing to send result to renderer...`);
        console.log(`[DEBUG]   Action: ${action}`);
        console.log(`[DEBUG]   Result keys:`, Object.keys(json));
        console.log(`[DEBUG]   Window visible: ${mainWindow.isVisible()}`);
        console.log(`[DEBUG]   Window focused: ${mainWindow.isFocused()}`);
        console.log(`[DEBUG]   WebContents ready: ${!mainWindow.webContents.isDestroyed()}`);
        console.log(`[DEBUG]   WebContents URL: ${mainWindow.webContents.getURL()}`);
        
        try {
          console.log(`[DEBUG] Sending action-result IPC message...`);
          console.log(`[DEBUG]   Channel: 'action-result'`);
          console.log(`[DEBUG]   Data:`, JSON.stringify({ action, result: json }, null, 2));
          
          // Verify webContents is valid before sending
          if (!mainWindow || !mainWindow.webContents || mainWindow.webContents.isDestroyed()) {
            console.error(`[DEBUG] ERROR: WebContents is destroyed or invalid!`);
            return;
          }
          
          // Try sending the message
          const sendResult = mainWindow.webContents.send('action-result', { action, result: json });
          console.log(`[DEBUG] Step 10: IPC message sent (send returned: ${sendResult})`);
          
          // Also try using executeJavaScript as a fallback to directly update the UI
          console.log(`[DEBUG] Attempting direct JavaScript execution as fallback...`);
          const screenshotData = JSON.stringify({ action, result: json });
          mainWindow.webContents.executeJavaScript(`
            (function() {
              console.log('[MAIN->RENDERER] Direct screenshot update');
              try {
                const data = ${screenshotData};
                const container = document.getElementById('screenshot-container');
                const image = document.getElementById('screenshot-image');
                
                if (!container || !image) {
                  console.error('[MAIN->RENDERER] Container or image element not found');
                  return 'Elements not found';
                }
                
                if (data.result && data.result.image_path) {
                  console.log('[MAIN->RENDERER] Setting image path:', data.result.image_path);
                  const imageUrl = window.electronAPI ? window.electronAPI.pathToFileUrl(data.result.image_path) : 'file:///' + data.result.image_path.replace(/\\\\/g, '/');
                  console.log('[MAIN->RENDERER] Image URL:', imageUrl);
                  
                  container.style.display = 'block';
                  image.style.display = 'block';
                  image.src = imageUrl;
                  
                  image.onload = () => {
                    console.log('[MAIN->RENDERER] Image loaded successfully!');
                  };
                  
                  image.onerror = (e) => {
                    console.error('[MAIN->RENDERER] Image load error:', e);
                  };
                  
                  return 'Image set';
                } else {
                  console.error('[MAIN->RENDERER] No image_path in data');
                  return 'No image_path';
                }
              } catch (e) {
                console.error('[MAIN->RENDERER] Error:', e);
                return 'Error: ' + e.message;
              }
            })();
          `).then(result => {
            console.log(`[DEBUG] Direct JavaScript execution result: ${result}`);
          }).catch(err => {
            console.error(`[DEBUG] Direct JavaScript execution error:`, err);
          });
          
        } catch (ipcError) {
          console.error(`[DEBUG] ERROR sending IPC message:`, ipcError);
          console.error(`[DEBUG]   Error type:`, ipcError.constructor.name);
          console.error(`[DEBUG]   Error message:`, ipcError.message);
          console.error(`[DEBUG]   Stack:`, ipcError.stack);
        }
        
        console.log(`[DEBUG] ========== FLOW COMPLETE ==========\n`);
      } catch (e) {
        console.error('\n[DEBUG] ========== UNEXPECTED ERROR ==========');
        console.error(`[DEBUG] Error:`, e);
        console.error(`[DEBUG] Error type:`, e.constructor.name);
        console.error(`[DEBUG] Error message:`, e.message);
        if (e.stack) {
          console.error(`[DEBUG] Stack trace:`, e.stack);
        }
        console.error(`[DEBUG] Sending error to renderer...`);
        mainWindow.webContents.send('action-error', { action, error: String(e) });
        console.error(`[DEBUG] ========================================\n`);
      }
    });
    if (!ok) {
      console.warn(`Shortcut registration failed for ${combo}`);
    } else {
      console.log(`Shortcut registered successfully: ${combo}`);
    }
  }
});

app.on('will-quit', () => {
  globalShortcut.unregisterAll();
});
