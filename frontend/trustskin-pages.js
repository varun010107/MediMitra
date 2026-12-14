import { readFileSync } from 'node:fs'
import { fileURLToPath } from 'node:url'

// Load the pinned pages without mounting a second React root or global styles.
export default function trustSkinPages() {
  const source = fileURLToPath(new URL('../TrustSkin-AI/frontend/src/main.jsx', import.meta.url))
  const id = fileURLToPath(new URL('./src/modules/skin/upstream.jsx', import.meta.url)).replaceAll('\\', '/')
  return {
    name: 'trustskin-pages',
    enforce: 'pre',
    load(name) {
      if (name !== id) return
      this.addWatchFile(source)
      const entry = readFileSync(source, 'utf8')
      const start = entry.indexOf('const names=')
      const end = entry.indexOf('function App()')
      if (start < 0 || end <= start) this.error('TrustSkin entry changed. Review the page adapter.')
      const pages = entry.slice(start, end)
        // The study pages describe historical ResNet runs. Live labels come from the API.
        .replace('HAM10000 · ResNet18 ·', 'HAM10000 ·')
        .replace('names[info.data.experiment]', 'info.data.architecture_name + " · " + info.data.preprocessing.size[0] + " px"')
        .replace('The original application model remains selected.', 'This historical comparison predates the improvement study.')
        .replace('The service retains its existing ResNet18;', 'The active model is listed first and')
        .replace('A ResNet18 classifier is evaluated', 'The historical study evaluated ResNet18')
        .replace(/The application uses the lesion plain-CE checkpoint.*?selection record\./,
          'The Models tab identifies the active classifier. The default is ConvNeXt-Tiny at 224 px from the improvement study.')
        .replaceAll('<a ', '<HLink ')
        .replaceAll('</a>', '</HLink>')
      return `
        import React, {useEffect,useRef,useState} from 'react'
        import {Link} from 'react-router-dom'
        const API = import.meta.env.VITE_SKIN_API_BASE || '/api/skin'
        export function HLink({href, ...props}) {
          const page = href.slice(1)
          return <Link to={page === 'home' ? '/skin' : '/skin/' + page} {...props}/>
        }
        ${pages}
        export {Home, Analyze, Research, Models, About}
      `
    },
  }
}
