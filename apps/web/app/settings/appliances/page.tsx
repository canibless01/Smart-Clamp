"use client";
import AppShell from '@/components/AppShell';
import ApplianceInventory from '@/components/ApplianceInventory';
export default function Page(){return <AppShell><div className="overview-heading"><div><h1>Appliances & guidance</h1><p>Your private manual inventory and configured guidance. No appliance-level consumption is inferred.</p></div></div><ApplianceInventory/></AppShell>;}
