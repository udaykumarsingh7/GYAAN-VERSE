import { Loader2, AlertCircle, CheckCircle2, Info } from 'lucide-react';

export function Spinner({ size = 'md', className = '' }) {
  const sizes = { sm: 'h-4 w-4', md: 'h-5 w-5', lg: 'h-8 w-8' };
  return (
    <Loader2
      className={`animate-spin text-brand-600 ${sizes[size] || sizes.md} ${className}`}
      aria-label="Loading"
    />
  );
}

export function Button({
  children,
  type = 'button',
  variant = 'primary',
  loading = false,
  disabled = false,
  className = '',
  ...props
}) {
  const base =
    'btn-tactile inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold focus:outline-none focus:ring-2 focus:ring-brand-500 focus:ring-offset-2 focus:ring-offset-[#F7F3EA] disabled:cursor-not-allowed disabled:opacity-60';
  const variants = {
    primary:
      'bg-brand-600 text-white hover:bg-brand-700 shadow-[0_3px_10px_-2px_rgba(201,93,59,0.45),inset_0_1px_0_rgba(255,255,255,0.22)]',
    secondary:
      'bg-[#FCFBF7] text-[#1E2421] border border-[#E8E0D2] hover:bg-[#F3EDE2] shadow-[0_2px_6px_-2px_rgba(30,36,33,0.08),inset_0_1px_0_rgba(255,255,255,0.9)]',
    ghost: 'text-[#5C6560] hover:bg-[#EFE8DB] hover:text-[#1E2421]',
    danger:
      'bg-rose-600 text-white hover:bg-rose-700 shadow-[0_3px_10px_-2px_rgba(225,29,72,0.35),inset_0_1px_0_rgba(255,255,255,0.2)]',
  };

  return (
    <button
      type={type}
      disabled={disabled || loading}
      className={`${base} ${variants[variant] || variants.primary} ${className}`}
      {...props}
    >
      {loading && <Loader2 className="h-4 w-4 animate-spin" aria-hidden="true" />}
      {children}
    </button>
  );
}

export function Card({ children, className = '' }) {
  return (
    <div className={`card-tactile rounded-2xl p-6 ${className}`}>
      {children}
    </div>
  );
}

export function Input({ label, id, error, helperText, className = '', ...props }) {
  return (
    <div className="space-y-1.5">
      {label && (
        <label htmlFor={id} className="block text-sm font-medium text-[#3C4540]">
          {label}
        </label>
      )}
      <input
        id={id}
        className={`block w-full rounded-xl border bg-[#FCFBF7] px-3.5 py-2.5 text-sm text-[#1E2421] placeholder-[#8A928C] shadow-sm transition focus:border-brand-500 focus:outline-none focus:ring-2 focus:ring-brand-500/20 disabled:bg-[#F3EDE2] disabled:text-[#646E68] ${
          error ? 'border-rose-400 focus:border-rose-500 focus:ring-rose-500/20' : 'border-[#E2D9C8]'
        } ${className}`}
        {...props}
      />
      {error && <p className="text-xs font-medium text-rose-600">{error}</p>}
      {!error && helperText && <p className="text-xs text-[#646E68]">{helperText}</p>}
    </div>
  );
}

export function Alert({ variant = 'info', title, children, className = '' }) {
  const styles = {
    error: {
      box: 'border-rose-200 bg-rose-50/90 text-rose-900',
      icon: <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />,
    },
    success: {
      box: 'border-emerald-200 bg-emerald-50/90 text-emerald-900',
      icon: <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-700" />,
    },
    info: {
      box: 'border-brand-200 bg-brand-50 text-brand-900',
      icon: <Info className="mt-0.5 h-4 w-4 shrink-0 text-brand-600" />,
    },
  };
  const active = styles[variant] || styles.info;

  return (
    <div
      role={variant === 'error' ? 'alert' : 'status'}
      className={`flex items-start gap-2.5 rounded-xl border p-3.5 text-sm shadow-sm ${active.box} ${className}`}
    >
      {active.icon}
      <div className="space-y-0.5">
        {title && <p className="font-semibold">{title}</p>}
        <div>{children}</div>
      </div>
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="card-tactile flex flex-col items-center justify-center rounded-2xl border-dashed border-[#D8CEBC] px-6 py-14 text-center">
      {Icon && (
        <div className="icon-badge-3d mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-brand-50 text-brand-600">
          <Icon className="h-6 w-6" />
        </div>
      )}
      <h3 className="font-serif text-lg font-semibold text-[#1E2421]">{title}</h3>
      <p className="mt-1.5 max-w-md text-sm text-[#646E68]">{description}</p>
      {action && <div className="mt-5">{action}</div>}
    </div>
  );
}
