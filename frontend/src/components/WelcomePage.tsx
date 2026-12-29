import { LockIcon } from 'lucide-react'

import { AppTitle } from '@/components/AppTitle'
import { AuthorFooter } from '@/components/AuthorFooter'
import { HowItWorks } from '@/components/HowItWorks'
import { buttonVariants } from '@/components/ui/button'
import { APP_URL } from '@/lib/env'
import { cn } from '@/lib/utils'

const CODE_URL = 'https://github.com/joseandres-rp/e2e-invoice-review'

/** The public page. Anyone can open it, so it must never call the API. */
export function WelcomePage() {
  return (
    <div className="mx-auto flex min-h-svh w-full max-w-3xl flex-col px-4">
      <main className="flex flex-1 flex-col justify-center gap-8 py-12">
        <header className="flex items-start justify-between gap-4">
          <AppTitle />
          <a href={APP_URL} className={cn(buttonVariants())}>
            Sign in
          </a>
        </header>

        <HowItWorks />

        <section
          aria-labelledby="invitation-title"
          className="grid grid-cols-[auto_1fr] gap-x-3 rounded-xl border p-6"
        >
          <LockIcon aria-hidden className="size-5 translate-y-0.5 text-muted-foreground" />
          <div className="space-y-2">
            <h2 id="invitation-title" className="font-medium">
              This demo is invitation only
            </h2>
            <p className="text-sm text-muted-foreground">
              Every document is read by paid AI services in Azure. Access is limited to invited people,
              which prevents misuse and keeps the costs under control.
            </p>
            <p className="text-sm text-muted-foreground">
              Invited? Sign in with the Microsoft account that received the invitation.
            </p>
            <a href={CODE_URL} className={cn(buttonVariants({ variant: 'outline' }), 'mt-2')}>
              View the code on GitHub
            </a>
          </div>
        </section>
      </main>
      <AuthorFooter />
    </div>
  )
}
