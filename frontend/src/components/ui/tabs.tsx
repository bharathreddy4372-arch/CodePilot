"use client";

import * as React from 'react';
import * as TabsPrimitive from '@radix-ui/react-tabs';
import { cn } from '@/lib/utils';

const Tabs = TabsPrimitive.Root;

const TabsList = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.List>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.List>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.List
    ref={ref}
    className={cn('inline-flex h-9 items-center space-x-1 bg-panelHeader px-1', className)}
    {...props}
  />
));
TabsList.displayName = TabsPrimitive.List.displayName;

const TabsTrigger = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Trigger>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Trigger>
>(({ className, ...props }, ref) => (
  <TabsPrimitive.Trigger
    ref={ref}
    className={cn(
      'inline-flex items-center space-x-1.5 px-3 py-1 text-xs font-mono rounded-t border-t border-x border-transparent text-slate-400 transition',
      'data-[state=active]:bg-panelBg data-[state=active]:border-borderSubtle data-[state=active]:text-neonCyan data-[state=active]:font-bold',
      'hover:text-slate-200',
      className
    )}
    {...props}
  />
));
TabsTrigger.displayName = TabsPrimitive.Trigger.displayName;

const TabsContent = React.forwardRef<
  React.ElementRef<typeof TabsPrimitive.Content>,
  React.ComponentPropsWithoutRef<typeof TabsPrimitive.Content>
>(({ className, ...props }, ref) => (
  // Only apply `display: flex` while active — Radix marks inactive panels with the native
  // `hidden` attribute, but an unconditional `flex` class here is an author-stylesheet rule
  // that overrides the UA `[hidden]{display:none}` rule (author beats UA regardless of
  // specificity), which kept every inactive panel in the flex layout and squeezed the
  // active one down to a sliver. Scoping the utility to data-[state=active] avoids that.
  <TabsPrimitive.Content
    ref={ref}
    className={cn(
      'data-[state=active]:flex-1 data-[state=active]:flex data-[state=active]:overflow-hidden focus-visible:outline-none',
      className
    )}
    {...props}
  />
));
TabsContent.displayName = TabsPrimitive.Content.displayName;

export { Tabs, TabsList, TabsTrigger, TabsContent };
