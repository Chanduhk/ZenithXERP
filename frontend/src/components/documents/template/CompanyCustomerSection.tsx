
import type { DocumentData } from './types';

interface CompanyCustomerSectionProps {
  data: DocumentData;
}

export function CompanyCustomerSection({ data }: CompanyCustomerSectionProps) {
  const customer = data.customer;
  const hasShipping = Boolean(customer?.shipping_address_line1 || customer?.shipping_city);

  return (
    <div className="w-full border-x border-b border-gray-400 p-2.5 text-xs text-gray-800 mb-0">
      <div className={hasShipping ? 'grid grid-cols-2 gap-4 divide-x divide-gray-300' : ''}>
        {/* Bill To */}
        <div className="flex flex-col">
          <div className="font-bold text-gray-900 text-xs mb-1">
            Bill To
          </div>
          
          {customer?.name && (
            <div className="font-bold text-gray-900 mb-0.5">{customer.name}</div>
          )}
          
          {/* Address Lines */}
          {customer?.billing_address_line1 ? (
            <>
              <div>{customer.billing_address_line1}</div>
              {customer?.billing_address_line2 && <div>{customer.billing_address_line2}</div>}
              {(customer?.billing_city || customer?.billing_state || customer?.billing_pincode) && (
                <div>
                  {[customer.billing_city, customer.billing_state, customer.billing_pincode].filter(Boolean).join(', ')}
                </div>
              )}
            </>
          ) : (
            <>
              {customer?.address && <div>{customer.address}</div>}
              {(customer?.city || customer?.state || customer?.pincode) && (
                <div>
                  {[customer.city, customer.state, customer.pincode].filter(Boolean).join(', ')}
                </div>
              )}
            </>
          )}

          <div className="mt-1 space-y-0.5 text-gray-700">
            {customer?.gstin && (
              <div><span className="font-semibold text-gray-800">GSTIN:</span> {customer.gstin}</div>
            )}
            {customer?.phone && (
              <div><span className="font-semibold text-gray-800">Phone:</span> {customer.phone}</div>
            )}
            {customer?.email && (
              <div><span className="font-semibold text-gray-800">Email:</span> {customer.email}</div>
            )}
          </div>
        </div>

        {/* Optional Ship To if distinct */}
        {hasShipping && (
          <div className="pl-4 flex flex-col">
            <div className="font-bold text-gray-900 text-xs mb-1">
              Ship To
            </div>
            <div>{customer.shipping_address_line1}</div>
            {customer?.shipping_address_line2 && <div>{customer.shipping_address_line2}</div>}
            {(customer?.shipping_city || customer?.shipping_state || customer?.shipping_pincode) && (
              <div>
                {[customer.shipping_city, customer.shipping_state, customer.shipping_pincode].filter(Boolean).join(', ')}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}

