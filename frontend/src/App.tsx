
import { useEffect, useRef, useState } from 'react'
import {
  ArrowUp, Bot, Check, ChefHat, Clock3, LoaderCircle,
  MapPin, Plus, ShoppingBag, Sparkles, Utensils, X,
} from 'lucide-react'
import './App.css'

const API = (import.meta.env.VITE_API_URL || '').replace(/\/+$/, '')

type Message = {
  role: 'user' | 'assistant'
  content: string
  tools?: { tool: string; status: string; arguments?: unknown }[]
}

type Profile = {
  city: string
  diet: string
  budget: number
  allergens: string
  address : string
}

type CartItem = {
  id: string
  dish_id: string
  dish_name: string
  veg_type: string
  quantity: number
  unit_price: number
  line_total: number
}

type Cart = {
  id: string
  restaurant_id: string | null
  restaurant_name: string | null
  items: CartItem[]
  subtotal: number
}

const suggestions = [
  'Find vegetarian food under ₹500',
  'Show me Jain-friendly restaurants',
  'I want something spicy for dinner',
  'Find highly rated South Indian food',
]

function App() {
  const [token, setToken] = useState(sessionStorage.getItem('twiggy_token') || '')
  const [profile, setProfile] = useState<Profile>({
    city: 'Bengaluru',
    diet: 'veg',
    budget: 500,
    allergens: '',
    address: '',
  })
  const [cart, setCart] = useState<Cart | null>(null)
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [loading, setLoading] = useState(false)
  const [setupLoading, setSetupLoading] = useState(false)
  const [error, setError] = useState('')
  const [showProfile, setShowProfile] = useState(!sessionStorage.getItem('twiggy_token'))
  const bottomRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages, loading])

  useEffect(() => {
  if (token) refreshCart()
  else setCart(null)
}, [token])

  async function refreshCart() {
  if (!token) return

  try {
    const response = await fetch(`${API}/api/cart/`, {
      headers: { Authorization: `Bearer ${token}` },
    })

    if (!response.ok) throw new Error('Could not load cart')

    const data: Cart = await response.json()
    setCart(data)
  } catch (err) {
    console.error('Cart refresh failed:', err)
  }
}

  async function createSession() {
    setSetupLoading(true)
    setError('')
    try {
      const response = await fetch(`${API}/api/eval/token`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          city: profile.city.trim(),
          diet: profile.diet,
          budget: Number(profile.budget),
          allergens: profile.allergens.split(',').map(x => x.trim()).filter(Boolean),
        }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Could not create session.')

      const addressResponse = await fetch(`${API}/api/auth/me/address`, {
        method: 'PATCH',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${data.token}`,
        },
        body: JSON.stringify({
          address: profile.address.trim(),
        }),
      })

      const addressData = await addressResponse.json()

      if (!addressResponse.ok) {
        throw new Error(addressData.detail || 'Could not save delivery address.')
      }

      sessionStorage.setItem('twiggy_token', data.token)
      setToken(data.token)
      setMessages([{
        role: 'assistant',
        content: `Hey there! I'm Genie, your food-ordering assistant. ✨\n\nI'll help you discover food in ${profile.city}, keeping your ${profile.diet} preferences and ₹${profile.budget} budget in mind. What are you craving?`,
      }])
      setShowProfile(false)
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong.')
    } finally {
      setSetupLoading(false)
    }
  }

  async function sendMessage(text = input) {
    const message = text.trim()
    if (!message || loading || !token) return

    const nextMessages: Message[] = [...messages, { role: 'user', content: message }]
    setMessages(nextMessages)
    setInput('')
    setLoading(true)
    setError('')

    try {
      const response = await fetch(`${API}/api/agent/chat`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message,
          history: messages.map(({ role, content }) => ({ role, content })),
        }),
      })
      const data = await response.json()
      if (!response.ok) throw new Error(data.detail || 'Genie could not respond.')
      setMessages([
        ...nextMessages,
        {
          role: 'assistant',
          content: data.reply,
          tools: data.tool_calls || [],
        },
      ])

      await refreshCart()
    } catch (err) {
      setMessages([
        ...nextMessages,
        {
          role: 'assistant',
          content: 'I hit a little snag connecting to Genie. Please try again.',
        },
      ])
      setError(err instanceof Error ? err.message : 'Request failed.')
    } finally {
      setLoading(false)
    }
  }

  function resetSession() {
    sessionStorage.removeItem('twiggy_token')
    setToken('')
    setMessages([])
    setShowProfile(true)
    setError('')
  }

  return (
    <main className="app-shell">
      <header className="topbar">
        <a className="brand" href="#">
          <span className="brand-icon"><Utensils size={19} /></span>
          <span>twiggy<span className="brand-light">genie</span></span>
        </a>
        <div className="topbar-right">
          <span className="connection"><span /> {token ? 'Connected' : 'Not connected'}</span>
          <button className="profile-button" onClick={() => setShowProfile(true)}>
            <span className="avatar">G</span>
            <span>My profile</span>
          </button>
        </div>
      </header>

      <section className="workspace">
        <div className="chat-panel">
          <div className="chat-heading">
            <div>
              <div className="eyebrow"><Sparkles size={13} /> YOUR PERSONAL FOOD ASSISTANT</div>
              <h1>What's cooking<span>?</span></h1>
              <p>Good food, great choices. Just tell Genie what you're craving.</p>
            </div>
            <div className="bot-orb"><Bot size={28} /></div>
          </div>

          <div className="chat-content">
            {!token ? (
              <div className="empty-state">
                <div className="empty-icon"><ChefHat size={32} /></div>
                <h2>Let's get you started.</h2>
                <p>Set your food preferences to start discovering dishes with Genie.</p>
                <button className="primary-button" onClick={() => setShowProfile(true)}>
                  Set up my profile <ArrowUp size={16} />
                </button>
              </div>
            ) : messages.length <= 1 ? (
              <div className="welcome-state">
                <div className="genie-avatar"><Sparkles size={20} /></div>
                <div className="welcome-copy">
                  <span className="message-label">GENIE · JUST NOW</span>
                  <p>{messages[0]?.content || 'Hey! What are you craving today?'}</p>
                </div>
                <div className="suggestion-area">
                  <span className="suggestion-label">TRY ASKING</span>
                  <div className="suggestions">
                    {suggestions.map(item => (
                      <button key={item} onClick={() => sendMessage(item)}>
                        {item} <ArrowUp size={13} />
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            ) : (
              <div className="messages">
                {messages.map((message, index) => (
                  <div className={`message-row ${message.role}`} key={index}>
                    {message.role === 'assistant' && (
                      <div className="genie-avatar small"><Sparkles size={16} /></div>
                    )}
                    <div className="message-body">
                      <span className="message-label">
                        {message.role === 'user' ? 'YOU' : 'GENIE'}
                      </span>
                      <div className="message-bubble">
                        {message.content.split('\n').map((line, i) => (
                          <span key={i}>{line || '\u00A0'}<br /></span>
                        ))}
                      </div>
                      {message.tools && message.tools.length > 0 && (
                        <div className="tool-traces">
                          {message.tools.map((tool, i) => (
                            <div className="tool-trace" key={`${tool.tool}-${i}`}>
                              <span className={tool.status === 'success' ? 'trace-check' : 'trace-error'}>
                                {tool.status === 'success' ? <Check size={12} /> : <X size={12} />}
                              </span>
                              <span>{tool.tool.replaceAll('_', ' ')}</span>
                              <span className="trace-status">{tool.status}</span>
                            </div>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                ))}
                {loading && (
                  <div className="message-row assistant">
                    <div className="genie-avatar small"><Sparkles size={16} /></div>
                    <div className="typing"><LoaderCircle className="spin" size={16} /> Genie is thinking...</div>
                  </div>
                )}
                <div ref={bottomRef} />
              </div>
            )}
          </div>

          {error && <div className="error-banner">{error}</div>}

          <div className="composer-wrap">
            <form className="composer" onSubmit={e => { e.preventDefault(); sendMessage() }}>
              <input
                value={input}
                onChange={e => setInput(e.target.value)}
                placeholder={token ? "Tell Genie what you're craving..." : 'Set up your profile to begin'}
                disabled={!token || loading}
              />
              <button type="submit" disabled={!token || loading || !input.trim()} aria-label="Send message">
                {loading ? <LoaderCircle className="spin" size={18} /> : <ArrowUp size={19} />}
              </button>
            </form>
            <div className="composer-note">
              <span><Sparkles size={12} /> POWERED BY GEMINI + MCP</span>
              <span>Genie always asks before ordering.</span>
            </div>
          </div>
        </div>

        <aside className="side-panel">
          <div className="side-heading">
            <div>
              <span className="eyebrow">YOUR ORDER</span>
              <h2><ShoppingBag size={19} /> Your cart</h2>
            </div>
            <span className="cart-tag">LIVE</span>
          </div>
          {cart && cart.items.length > 0 ? (
            <div className="cart-content">
              <p className="cart-restaurant">{cart.restaurant_name}</p>

              {cart.items.map(item => (
                <div className="cart-item" key={item.id}>
                  <div>
                    <strong>{item.dish_name}</strong>
                    <span>₹{Number(item.unit_price).toFixed(2)} × {item.quantity}</span>
                  </div>
                  <strong>₹{Number(item.line_total).toFixed(2)}</strong>
                </div>
              ))}

              <div className="cart-total">
                <span>Subtotal</span>
                <strong>₹{Number(cart.subtotal).toFixed(2)}</strong>
              </div>
            </div>
          ) : (
            <div className="cart-empty">
              <div className="cart-illustration"><ShoppingBag size={27} /></div>
              <h3>Your cart is waiting.</h3>
              <p>Ask Genie to find something delicious. Your cart will take shape as you order.</p>
            </div>
          )}
          <div className="side-divider" />
          <div className="delivery-card">
            <div className="delivery-icon"><MapPin size={17} /></div>
            <div>
              <span>DELIVERING TO</span>
              <strong>{profile.city || 'Your location'}</strong>
            </div>
          </div>
          <div className="delivery-card">
            <div className="delivery-icon"><Clock3 size={17} /></div>
            <div>
              <span>YOUR PREFERENCES</span>
              <strong>{profile.diet} · ₹{profile.budget} budget</strong>
            </div>
          </div>
          <div className="safety-note">
            <span><Check size={14} /></span>
            <p>Your dietary preferences and allergen restrictions are checked before items enter your cart.</p>
          </div>
          <button className="reset-button" onClick={resetSession}>Start a new session <Plus size={14} /></button>
          <div className="side-footer">MADE WITH <span>♥</span> FOR FOOD LOVERS</div>
        </aside>
      </section>

      {showProfile && (
        <div className="modal-backdrop">
          <form className="profile-modal" onSubmit={e => { e.preventDefault(); createSession() }}>
            <button type="button" className="modal-close" onClick={() => setShowProfile(false)}><X size={19} /></button>
            <div className="modal-icon"><ChefHat size={23} /></div>
            <span className="eyebrow">LET'S MAKE IT PERSONAL</span>
            <h2>Your food profile.</h2>
            <p>Genie uses these preferences to find food that works for you.</p>
            <label>
              CITY
              <input required value={profile.city} onChange={e => setProfile({ ...profile, city: e.target.value })} placeholder="e.g. Bengaluru" />
            </label>
            <label>
              DIETARY PREFERENCE
              <select value={profile.diet} onChange={e => setProfile({ ...profile, diet: e.target.value })}>
                <option value="veg">Vegetarian</option>
                <option value="jain">Jain</option>
                <option value="eggetarian">Eggetarian</option>
                <option value="nonveg">Non-vegetarian</option>
              </select>
            </label>
            <label>
              BUDGET (₹)
              <input type="number" min="1" max="100000" value={profile.budget} onChange={e => setProfile({ ...profile, budget: Number(e.target.value) })} />
            </label>
            <label>
              ALLERGENS <span className="optional">OPTIONAL · COMMA SEPARATED</span>
              <input value={profile.allergens} onChange={e => setProfile({ ...profile, allergens: e.target.value })} placeholder="e.g. peanuts, dairy, soy" />
            </label>
            <label>
              DELIVERY ADDRESS
              <input
                required
                value={profile.address}
                onChange={e =>
                  setProfile({ ...profile, address: e.target.value })
                }
                placeholder="House / street, locality, city"
              />
            </label>
            {error && <div className="error-banner">{error}</div>}
            <button className="primary-button full-button" type="submit" disabled={setupLoading}>
              {setupLoading ? <LoaderCircle className="spin" size={17} /> : <>Meet your Genie <ArrowUp size={16} /></>}
            </button>
            <span className="privacy-note">A fresh demo session will be created for you.</span>
          </form>
        </div>
      )}
    </main>
  )
}

export default App
