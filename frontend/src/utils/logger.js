// frontend/src/utils/logger.js
/**
 * 统一日志工具
 * 开发环境输出详细日志，生产环境只输出错误
 */

const LOG_LEVEL = import.meta.env.PROD ? 'error' : 'debug'

const logger = {
  debug: (...args) => {
    if (LOG_LEVEL === 'debug') {
      console.log('[DEBUG]', ...args)
    }
  },

  info: (...args) => {
    console.info('[INFO]', ...args)
  },

  warn: (...args) => {
    console.warn('[WARN]', ...args)
  },

  error: (...args) => {
    console.error('[ERROR]', ...args)
    // 生产环境可上报到服务端（后续扩展）
  }
}

export default logger